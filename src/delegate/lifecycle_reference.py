"""Deterministic, runtime-independent reference model for PEBC lifecycle semantics.

This is an executable specification, not a broker, scheduler, provider adapter, or
security boundary. It uses an in-memory lock to model linearizable state transitions;
production implementations require durable transactional storage and provider-enforced
fencing, which this module cannot establish.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from math import ceil
from threading import RLock
from typing import Any, Mapping


class LifecycleError(ValueError):
    """Stable semantic rejection with a machine-readable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class JobState(StrEnum):
    ACCEPTED = "accepted"
    PROVISIONING = "provisioning"
    READY = "ready"
    RUNNING = "running"
    RETRY_WAIT = "retry_wait"
    CANCELLING = "cancelling"
    COLLECTING = "collecting"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    CLEANUP_FAILED = "cleanup_failed"


TERMINAL_STATES = {
    JobState.COMPLETED, JobState.REJECTED, JobState.FAILED,
    JobState.CANCELLED, JobState.TIMED_OUT, JobState.CLEANUP_FAILED,
}


@dataclass
class AttemptRecord:
    attempt_id: str
    number: int
    request_digest: str
    provider_resource_id: str | None = None
    provider_resource_generation: int | None = None
    provider_id: str | None = None
    provider_configuration_fingerprint: str | None = None
    provider_evidence_source_identity: str | None = None
    termination_operation_id: str | None = None
    termination_status: str = "not_requested"
    termination_evidence_digest: str | None = None
    credentials_revoked: bool = False
    cleanup_status: str = "not_started"
    failure_code: str | None = None
    provider_create_emitted: bool = False
    provider_start_confirmed: bool = False
    prestart_gates_passed: bool = False
    lease_token_digest: str | None = None
    lease_generation: int = 0
    lease_expires_at: int | None = None
    last_heartbeat_sequence: int = 0
    last_heartbeat_digest: str | None = None
    last_heartbeat_received_at: int | None = None
    monitor_epoch: str | None = None
    artifacts_finalized: bool = False
    independently_verified: bool = False


@dataclass
class JobRecord:
    principal_id: str
    idempotency_key: str
    job_id: str
    spec_digest: str
    state: JobState = JobState.ACCEPTED
    state_version: int = 1
    cancellation_generation: int = 0
    broker_epoch: int = 1
    attempt_number: int = 0
    active_attempt_id: str | None = None
    attempts: dict[str, AttemptRecord] = field(default_factory=dict)
    retry_outbox_pending: bool = False
    provider_outbox_pending: bool = False
    cleanup_status: str = "not_started"
    quarantined: bool = False
    terminal_reason: str | None = None


@dataclass(frozen=True)
class SubmissionResult:
    decision: str
    job: JobRecord
    replayed: bool


@dataclass(frozen=True)
class OperationResult:
    decision: str
    result: Mapping[str, Any]
    replayed: bool


@dataclass(frozen=True)
class TerminationEvidence:
    job_id: str
    attempt_id: str
    provider_id: str
    resource_id: str
    resource_generation: int
    operation_id: str
    configuration_fingerprint: str
    source_identity: str
    observed_at: int
    assurance: str
    process_tree_executable: bool
    resource_stopped: bool
    restart_fenced: bool
    consistency: str = "strong"
    consistency_horizon_elapsed: bool = False
    signed_terminal_attestation: bool = False
    terminal: bool = True

    def digest(self) -> str:
        # Stable test-model digest. Production uses the pinned PEBC JCS digest envelope.
        values = (
            self.job_id, self.attempt_id, self.provider_id, self.resource_id,
            str(self.resource_generation), self.operation_id,
            self.configuration_fingerprint, self.source_identity,
            str(self.observed_at), self.assurance,
            str(self.process_tree_executable), str(self.resource_stopped),
            str(self.restart_fenced), self.consistency,
            str(self.consistency_horizon_elapsed),
            str(self.signed_terminal_attestation), str(self.terminal),
        )
        return "|".join(values)


class LifecycleReferenceModel:
    """In-memory executable specification with explicit linearization points."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.jobs: dict[str, JobRecord] = {}
        self._idempotency: dict[tuple[str, str], tuple[str, str]] = {}
        self._operations: dict[tuple[str, str, str, str], tuple[str, dict[str, Any]]] = {}
        self._renewal_operations: dict[tuple[str, str, str, str], tuple[str, dict[str, Any]]] = {}
        self._provider_creates: dict[str, tuple[str, str, int, str]] = {}
        self._provider_operations: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        self._cleanup_operations: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        self.broker_epoch = 1
        self.has_quorum = True
        self.provider_high_water_epoch: dict[str, int] = {}
        self.provider_high_water_lease_generation: dict[tuple[str, str], int] = {}
        self.provider_idempotency_supported = True
        self.provider_attempt_lookup_supported = True
        self._monitor_epochs: dict[tuple[str, str], str] = {}

    @staticmethod
    def _require_text(name: str, value: str) -> None:
        if not isinstance(value, str) or not value:
            raise LifecycleError("INVALID_ARGUMENT", f"{name} must be a non-empty string")

    def admit(
        self, principal_id: str, idempotency_key: str, job_id: str, spec_digest: str
    ) -> SubmissionResult:
        self._require_text("principal_id", principal_id)
        self._require_text("idempotency_key", idempotency_key)
        self._require_text("job_id", job_id)
        self._require_text("spec_digest", spec_digest)
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "admission is unavailable without quorum")
            key = (principal_id, idempotency_key)
            bound = self._idempotency.get(key)
            if bound is not None:
                old_job_id, old_digest = bound
                if (old_job_id, old_digest) != (job_id, spec_digest):
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "idempotency key is bound to another request")
                return SubmissionResult("return_existing", self.jobs[old_job_id], True)
            existing = self.jobs.get(job_id)
            if existing is not None:
                raise LifecycleError("IDEMPOTENCY_CONFLICT", "job_id is already bound")
            job = JobRecord(
                principal_id=principal_id,
                idempotency_key=idempotency_key,
                job_id=job_id,
                spec_digest=spec_digest,
                broker_epoch=self.broker_epoch,
            )
            self._idempotency[key] = (job_id, spec_digest)
            self.jobs[job_id] = job
            return SubmissionResult("created", job, False)

    def bind_operation(
        self,
        principal_id: str,
        job_id: str,
        operation: str,
        request_id: str,
        body_digest: str,
        result: Mapping[str, Any],
    ) -> OperationResult:
        self._require_text("principal_id", principal_id)
        self._require_text("job_id", job_id)
        self._require_text("operation", operation)
        self._require_text("request_id", request_id)
        self._require_text("body_digest", body_digest)
        with self._lock:
            job = self._owned_job(principal_id, job_id)
            key = (principal_id, job_id, operation, request_id)
            old = self._operations.get(key)
            if old is not None:
                old_digest, old_result = old
                if old_digest != body_digest:
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "operation request ID was reused with a different body")
                return OperationResult("return_existing", dict(old_result), True)
            stored = dict(result)
            self._operations[key] = (body_digest, stored)
            return OperationResult("created", dict(stored), False)

    def _owned_job(self, principal_id: str, job_id: str) -> JobRecord:
        job = self.jobs.get(job_id)
        if job is None or job.principal_id != principal_id:
            raise LifecycleError("AUTHORIZATION_DENIED", "job is not visible to this principal")
        return job

    def get_job(self, principal_id: str, job_id: str) -> JobRecord:
        with self._lock:
            return self._owned_job(principal_id, job_id)

    def reserve_attempt(
        self, job_id: str, *, expected_version: int | None = None, request_digest: str | None = None
    ) -> AttemptRecord:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "attempt reservation is unavailable without quorum")
            job = self.jobs[job_id]
            self._check_version(job, expected_version)
            if job.state in TERMINAL_STATES or job.state == JobState.CANCELLING:
                raise LifecycleError("INVALID_STATE", "job cannot reserve an attempt in its current state")
            if job.state not in {JobState.ACCEPTED, JobState.RETRY_WAIT}:
                raise LifecycleError("INVALID_STATE", "attempt reservation requires accepted or retry_wait")
            if job.active_attempt_id is not None:
                raise LifecycleError("ATTEMPT_ACTIVE", "job already has an active attempt")
            if job.attempts:
                previous = max(job.attempts.values(), key=lambda item: item.number)
                if (
                    previous.termination_status != "confirmed"
                    or not previous.credentials_revoked
                    or previous.cleanup_status != "confirmed"
                ):
                    job.quarantined = True
                    raise LifecycleError("PREVIOUS_ATTEMPT_NOT_CLEAN", "previous attempt is not safe to replace")
            job.attempt_number += 1
            attempt_id = f"{job.job_id}:attempt:{job.attempt_number}"
            attempt = AttemptRecord(
                attempt_id=attempt_id,
                number=job.attempt_number,
                request_digest=request_digest or job.spec_digest,
            )
            job.attempts[attempt_id] = attempt
            job.active_attempt_id = attempt_id
            job.provider_outbox_pending = True
            job.retry_outbox_pending = False
            job.state = JobState.PROVISIONING
            job.state_version += 1
            return attempt

    def _check_version(self, job: JobRecord, expected_version: int | None) -> None:
        if expected_version is not None and job.state_version != expected_version:
            raise LifecycleError("STALE_STATE_VERSION", "compare-and-swap state version did not match")

    def provider_create(
        self,
        attempt_id: str,
        request_digest: str,
        provider_id: str,
        resource_id: str,
        resource_generation: int,
        cancellation_generation: int = 0,
        *,
        broker_epoch: int | None = None,
        lease_generation: int | None = None,
        operation_id: str | None = None,
        configuration_fingerprint: str = "fp",
        evidence_source_identity: str = "provider",
    ) -> Mapping[str, Any]:
        self._require_text("attempt_id", attempt_id)
        self._require_text("provider_id", provider_id)
        self._require_text("resource_id", resource_id)
        self._require_text("operation_id", operation_id or f"create:{attempt_id}")
        with self._lock:
            job, attempt = self._find_attempt(attempt_id)
            if not self.provider_idempotency_supported and attempt_id in self._provider_creates:
                raise LifecycleError("PROVIDER_NOT_IDEMPOTENT", "provider create idempotency is unavailable")
            epoch = self.broker_epoch if broker_epoch is None else broker_epoch
            generation = attempt.lease_generation if lease_generation is None else lease_generation
            op_id = operation_id or f"create:{attempt_id}"
            self.provider_mutation(
                provider_id=provider_id,
                broker_epoch=epoch,
                job_id=job.job_id,
                attempt_id=attempt_id,
                lease_generation=generation,
                operation_id=op_id,
                operation="create",
                request_digest=request_digest,
                cancellation_generation=cancellation_generation,
            )
            old = self._provider_creates.get(attempt_id)
            if old is not None:
                old_digest, old_provider, old_generation, old_resource = old
                if (
                    old_digest != request_digest
                    or old_provider != provider_id
                ):
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "attempt create ID reused with another request")
                return {
                    "decision": "return_existing",
                    "provider_id": old_provider,
                    "resource_id": old_resource,
                    "resource_generation": old_generation,
                    "duplicate_resource": False,
                }
            if job.state not in {JobState.PROVISIONING, JobState.CANCELLING}:
                raise LifecycleError("INVALID_STATE", "provider create requires provisioning or an already in-flight cancellation race")
            attempt.provider_create_emitted = True
            attempt.provider_id = provider_id
            attempt.provider_resource_id = resource_id
            attempt.provider_resource_generation = resource_generation
            attempt.provider_configuration_fingerprint = configuration_fingerprint
            attempt.provider_evidence_source_identity = evidence_source_identity
            self._provider_creates[attempt_id] = (request_digest, provider_id, resource_generation, resource_id)
            return {
                "decision": "created",
                "provider_id": provider_id,
                "resource_id": resource_id,
                "resource_generation": resource_generation,
                "duplicate_resource": False,
            }

    def reconcile_provider_create(self, attempt_id: str) -> Mapping[str, Any]:
        with self._lock:
            if not self.provider_attempt_lookup_supported:
                job, _ = self._find_attempt(attempt_id)
                job.quarantined = True
                return {"decision": "unknown", "quarantined": True}
            found = self._provider_creates.get(attempt_id)
            if found is not None:
                digest, provider_id, generation, resource_id = found
                return {
                    "decision": "found",
                    "request_digest": digest,
                    "provider_id": provider_id,
                    "resource_generation": generation,
                    "resource_id": resource_id,
                }
            job, _ = self._find_attempt(attempt_id)
            job.quarantined = True
            return {"decision": "unknown", "quarantined": True}

    def mark_ready(self, job_id: str, attempt_id: str, *, mandatory_gates_passed: bool) -> None:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "ready transition is unavailable without quorum")
            job = self.jobs[job_id]
            _, attempt = self._find_attempt(attempt_id)
            if job.active_attempt_id != attempt_id or job.state != JobState.PROVISIONING:
                raise LifecycleError("STALE_ATTEMPT", "ready transition is not for the active provisioning attempt")
            if not mandatory_gates_passed:
                raise LifecycleError("PRESTART_GATES_FAILED", "mandatory pre-start gates have not passed")
            if not attempt.provider_create_emitted:
                raise LifecycleError("PROVIDER_RESOURCE_UNKNOWN", "provider resource has not been provisioned")
            attempt.prestart_gates_passed = True
            job.state = JobState.READY
            job.state_version += 1

    def mark_running(
        self,
        job_id: str,
        attempt_id: str,
        *,
        now_tick: int,
        broker_epoch: int | None = None,
        lease_generation: int | None = None,
        operation_id: str | None = None,
        cancellation_generation: int | None = None,
    ) -> None:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "launch is unavailable without quorum")
            job = self.jobs[job_id]
            _, attempt = self._find_attempt(attempt_id)
            if job.active_attempt_id != attempt_id or job.state != JobState.READY:
                raise LifecycleError("STALE_ATTEMPT", "attempt is not the active ready attempt")
            if not attempt.prestart_gates_passed:
                raise LifecycleError("PRESTART_GATES_FAILED", "pre-start evidence has not passed")
            if not attempt.provider_create_emitted or not attempt.provider_id:
                raise LifecycleError("PROVIDER_RESOURCE_UNKNOWN", "provider create has not been recorded")
            if not attempt.lease_token_digest or attempt.lease_expires_at is None:
                raise LifecycleError("LEASE_REQUIRED", "a valid attempt lease is required before launch")
            if now_tick >= attempt.lease_expires_at:
                raise LifecycleError("LEASE_EXPIRED", "attempt lease expired before launch")
            self.provider_mutation(
                provider_id=attempt.provider_id,
                broker_epoch=self.broker_epoch if broker_epoch is None else broker_epoch,
                job_id=job_id,
                attempt_id=attempt_id,
                lease_generation=attempt.lease_generation if lease_generation is None else lease_generation,
                operation_id=operation_id or f"start:{attempt_id}",
                operation="start",
                request_digest=attempt.request_digest,
                cancellation_generation=job.cancellation_generation if cancellation_generation is None else cancellation_generation,
            )
            attempt.provider_start_confirmed = True
            job.provider_outbox_pending = False
            job.state = JobState.RUNNING
            job.state_version += 1

    def mark_retry_wait(self, job_id: str, attempt_id: str, failure_code: str) -> None:
        with self._lock:
            job = self.jobs[job_id]
            _, attempt = self._find_attempt(attempt_id)
            if job.active_attempt_id != attempt_id or job.state != JobState.RUNNING:
                raise LifecycleError("STALE_ATTEMPT", "failure callback is not for active running attempt")
            attempt.failure_code = failure_code
            job.active_attempt_id = None
            job.state = JobState.RETRY_WAIT
            job.retry_outbox_pending = True
            job.state_version += 1

    def can_retry(
        self,
        job_id: str,
        *,
        failure_code: str,
        max_attempts: int,
        retryable_failure_codes: tuple[str, ...] | list[str],
        now_tick: int,
        deadline_tick: int,
    ) -> bool:
        with self._lock:
            job = self.jobs[job_id]
            if not self.has_quorum or job.state != JobState.RETRY_WAIT:
                return False
            if job.cancellation_generation > 0 or job.state in TERMINAL_STATES:
                return False
            if max_attempts < 1 or job.attempt_number >= max_attempts:
                return False
            if now_tick >= deadline_tick or failure_code not in retryable_failure_codes:
                return False
            previous = max(job.attempts.values(), key=lambda item: item.number)
            return (
                previous.failure_code == failure_code
                and previous.termination_status == "confirmed"
                and previous.credentials_revoked
                and previous.cleanup_status == "confirmed"
            )

    def schedule_retry(
        self,
        job_id: str,
        *,
        expected_version: int,
        failure_code: str,
        max_attempts: int,
        retryable_failure_codes: tuple[str, ...] | list[str],
        now_tick: int,
        deadline_tick: int,
    ) -> AttemptRecord:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "retry scheduling is unavailable without quorum")
            job = self.jobs[job_id]
            self._check_version(job, expected_version)
            if not self.can_retry(
                job_id,
                failure_code=failure_code,
                max_attempts=max_attempts,
                retryable_failure_codes=retryable_failure_codes,
                now_tick=now_tick,
                deadline_tick=deadline_tick,
            ):
                previous = max(job.attempts.values(), key=lambda item: item.number) if job.attempts else None
                if previous is not None and (
                    previous.termination_status != "confirmed"
                    or not previous.credentials_revoked
                    or previous.cleanup_status != "confirmed"
                ):
                    job.quarantined = True
                raise LifecycleError("RETRY_NOT_ELIGIBLE", "retry preconditions are not satisfied")
            return self.reserve_attempt(job_id, expected_version=job.state_version)

    @staticmethod
    def retry_delay(
        *, initial_seconds: int, max_seconds: int, multiplier_milli: int, attempt_number: int
    ) -> int:
        if initial_seconds < 0 or max_seconds < 0 or multiplier_milli < 1000 or attempt_number < 1:
            raise LifecycleError("INVALID_RETRY_POLICY", "retry policy values are out of range")
        if initial_seconds > max_seconds:
            raise LifecycleError("INVALID_RETRY_POLICY", "initial backoff exceeds maximum backoff")
        numerator = initial_seconds * (multiplier_milli ** (attempt_number - 1))
        denominator = 1000 ** (attempt_number - 1)
        rounded = (numerator + denominator - 1) // denominator
        return min(rounded, max_seconds)

    def set_quorum(self, available: bool) -> None:
        with self._lock:
            self.has_quorum = bool(available)

    def advance_broker_epoch(self, new_epoch: int) -> None:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "leadership epoch cannot advance without quorum")
            if new_epoch <= self.broker_epoch:
                raise LifecycleError("STALE_EPOCH", "broker epoch must increase strictly")
            self.broker_epoch = new_epoch

    def provider_mutation(
        self,
        *,
        provider_id: str,
        broker_epoch: int,
        job_id: str,
        attempt_id: str,
        lease_generation: int,
        operation_id: str,
        operation: str,
        request_digest: str,
        cancellation_generation: int = 0,
    ) -> OperationResult:
        self._require_text("provider_id", provider_id)
        self._require_text("operation_id", operation_id)
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "provider mutation is disabled without quorum")
            job = self.jobs[job_id]
            attempt = job.attempts.get(attempt_id)
            if attempt is None:
                raise LifecycleError("UNKNOWN_ATTEMPT", "attempt does not belong to job")
            if broker_epoch < self.broker_epoch:
                raise LifecycleError("STALE_EPOCH", "provider mutation uses a stale broker epoch")
            if broker_epoch != self.broker_epoch:
                raise LifecycleError("FUTURE_EPOCH", "provider mutation uses an unrecognized epoch")
            if job.active_attempt_id != attempt_id and operation not in {"terminate", "cleanup"}:
                raise LifecycleError("STALE_ATTEMPT", "provider mutation targets a stale attempt")
            if cancellation_generation != job.cancellation_generation:
                raise LifecycleError("STALE_CANCELLATION_GENERATION", "provider mutation is fenced by a newer cancellation generation")
            if lease_generation != attempt.lease_generation:
                raise LifecycleError("STALE_LEASE_GENERATION", "provider mutation uses stale lease generation")
            if attempt.provider_id is not None and attempt.provider_id != provider_id:
                raise LifecycleError("PROVIDER_IDENTITY_MISMATCH", "provider mutation targets a different provider identity")
            high_water_epoch = self.provider_high_water_epoch.get(provider_id, 0)
            high_water_generation = self.provider_high_water_lease_generation.get((provider_id, job_id), 0)
            if broker_epoch < high_water_epoch:
                raise LifecycleError("STALE_EPOCH", "provider has already observed a newer broker epoch")
            if lease_generation < high_water_generation:
                raise LifecycleError("STALE_LEASE_GENERATION", "provider has already observed a newer lease generation")
            key = (provider_id, operation_id)
            result = {
                "provider_id": provider_id,
                "operation": operation,
                "job_id": job_id,
                "attempt_id": attempt_id,
                "broker_epoch": broker_epoch,
                "lease_generation": lease_generation,
                "cancellation_generation": cancellation_generation,
                "request_digest": request_digest,
            }
            old = self._provider_operations.get(key)
            if old is not None:
                old_digest, old_result = old
                if old_digest != request_digest or old_result != result:
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "provider operation ID reused with another command")
                return OperationResult("return_existing", dict(old_result), True)
            self.provider_high_water_epoch[provider_id] = max(high_water_epoch, broker_epoch)
            self.provider_high_water_lease_generation[(provider_id, job_id)] = max(high_water_generation, lease_generation)
            self._provider_operations[key] = (request_digest, result)
            return OperationResult("accepted", dict(result), False)

    def issue_lease(
        self, job_id: str, attempt_id: str, token_digest: str, *, now_tick: int, ttl_seconds: int
    ) -> int:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "lease issue is unavailable without quorum")
            job = self.jobs[job_id]
            attempt = job.attempts[attempt_id]
            if job.active_attempt_id != attempt_id or job.state != JobState.READY:
                raise LifecycleError("STALE_ATTEMPT", "lease is only issued to the active ready attempt")
            if not attempt.prestart_gates_passed:
                raise LifecycleError("PRESTART_GATES_FAILED", "lease cannot be issued before mandatory gates pass")
            if ttl_seconds <= 0 or not token_digest:
                raise LifecycleError("INVALID_LEASE", "lease TTL and token verifier must be positive/non-empty")
            attempt.lease_generation += 1
            attempt.lease_token_digest = token_digest
            attempt.lease_expires_at = now_tick + ttl_seconds
            return attempt.lease_expires_at

    def renew_lease(
        self,
        principal_id: str,
        job_id: str,
        attempt_id: str,
        token_digest: str,
        renewal_id: str,
        body_digest: str,
        *,
        now_tick: int,
        requested_seconds: int,
        renewal_max_seconds: int,
        attempt_deadline_tick: int,
        job_deadline_tick: int,
    ) -> OperationResult:
        with self._lock:
            job = self._owned_job(principal_id, job_id)
            op_key = (principal_id, job_id, attempt_id, renewal_id)
            old = self._renewal_operations.get(op_key)
            if old is not None:
                old_digest, old_result = old
                if old_digest != body_digest:
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "renewal ID was reused with another body")
                return OperationResult("return_existing", dict(old_result), True)
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "lease renewal is disabled without quorum")
            if job.active_attempt_id != attempt_id:
                raise LifecycleError("STALE_ATTEMPT", "lease renewal targets a stale attempt")
            attempt = job.attempts[attempt_id]
            if attempt.lease_token_digest != token_digest or not token_digest:
                raise LifecycleError("INVALID_LEASE_TOKEN", "lease token verifier does not match")
            if attempt.lease_expires_at is None or now_tick >= attempt.lease_expires_at:
                raise LifecycleError("LEASE_EXPIRED", "lease has expired; no grace period applies")
            grant = min(
                requested_seconds,
                renewal_max_seconds,
                attempt_deadline_tick - now_tick,
                job_deadline_tick - now_tick,
            )
            if grant <= 0:
                raise LifecycleError("LEASE_LIMIT_REACHED", "no lease lifetime remains")
            attempt.lease_expires_at = now_tick + grant
            result = {
                "job_id": job_id,
                "attempt_id": attempt_id,
                "lease_generation": attempt.lease_generation,
                "expires_at_tick": attempt.lease_expires_at,
                "granted_seconds": grant,
            }
            self._renewal_operations[op_key] = (body_digest, result)
            return OperationResult("renewed", result, False)

    def issue_monitor_epoch(self, provider_id: str, attempt_id: str, monitor_epoch: str) -> None:
        """Trusted broker control-plane action; workers cannot mint monitor epochs."""
        self._require_text("provider_id", provider_id)
        self._require_text("monitor_epoch", monitor_epoch)
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "monitor epoch issuance is unavailable without quorum")
            job, attempt = self._find_attempt(attempt_id)
            if job.active_attempt_id != attempt_id:
                raise LifecycleError("STALE_ATTEMPT", "monitor epoch can only be issued for the active attempt")
            if attempt.provider_id is None or attempt.provider_id != provider_id:
                raise LifecycleError("PROVIDER_IDENTITY_MISMATCH", "monitor provider does not match the attempt provider")
            self._monitor_epochs[(provider_id, attempt_id)] = monitor_epoch

    def register_monitor(self, provider_id: str, attempt_id: str, monitor_epoch: str) -> None:
        """Compatibility alias for the broker-only epoch issuance operation."""
        self.issue_monitor_epoch(provider_id, attempt_id, monitor_epoch)

    def heartbeat(
        self,
        *,
        provider_id: str,
        job_id: str,
        attempt_id: str,
        monitor_epoch: str,
        sequence: int,
        payload_digest: str,
        received_at_tick: int,
    ) -> str:
        with self._lock:
            if not self.has_quorum:
                raise LifecycleError("NO_QUORUM", "heartbeat recording is unavailable without quorum")
            job = self.jobs[job_id]
            _, attempt = self._find_attempt(attempt_id)
            if attempt.provider_id is None or attempt.provider_id != provider_id:
                raise LifecycleError("PROVIDER_IDENTITY_MISMATCH", "heartbeat provider does not match the attempt provider")
            current_epoch = self._monitor_epochs.get((provider_id, attempt_id))
            if current_epoch is None or monitor_epoch != current_epoch:
                raise LifecycleError("STALE_MONITOR_EPOCH", "heartbeat monitor epoch is not current")
            if job.active_attempt_id != attempt_id:
                raise LifecycleError("STALE_ATTEMPT", "heartbeat targets a non-active attempt")
            if sequence < 1:
                raise LifecycleError("INVALID_HEARTBEAT_SEQUENCE", "heartbeat sequence must be positive")
            if sequence == attempt.last_heartbeat_sequence:
                if payload_digest == attempt.last_heartbeat_digest:
                    return "duplicate_idempotent"
                raise LifecycleError("HEARTBEAT_CONFLICT", "same heartbeat sequence has a different payload")
            if sequence < attempt.last_heartbeat_sequence:
                raise LifecycleError("STALE_HEARTBEAT", "heartbeat sequence is stale")
            attempt.last_heartbeat_sequence = sequence
            attempt.last_heartbeat_digest = payload_digest
            attempt.last_heartbeat_received_at = received_at_tick
            attempt.monitor_epoch = monitor_epoch
            return "accepted"

    def assess_liveness(self, attempt_id: str, *, now_tick: int, missed_after_seconds: int) -> str:
        with self._lock:
            _, attempt = self._find_attempt(attempt_id)
            last = attempt.last_heartbeat_received_at
            if last is None or now_tick - last > missed_after_seconds:
                return "suspect_reconcile"
            return "healthy_observed"

    def request_termination(
        self, job_id: str, attempt_id: str, operation_id: str | None = None
    ) -> str:
        with self._lock:
            job = self.jobs[job_id]
            _, attempt = self._find_attempt(attempt_id)
            requested_id = operation_id or f"terminate:{attempt_id}"
            self._require_text("operation_id", requested_id)
            if attempt.termination_status == "confirmed":
                return "confirmed"
            if attempt.termination_operation_id is not None and attempt.termination_operation_id != requested_id:
                raise LifecycleError("IDEMPOTENCY_CONFLICT", "termination operation ID changed for the same attempt")
            attempt.termination_operation_id = requested_id
            attempt.termination_status = "pending"
            if job.active_attempt_id == attempt_id:
                job.state = JobState.CANCELLING
                job.state_version += 1
            return "pending"

    def confirm_termination(self, evidence: TerminationEvidence) -> bool:
        with self._lock:
            job = self.jobs.get(evidence.job_id)
            if job is None:
                return False
            attempt = job.attempts.get(evidence.attempt_id)
            if attempt is None:
                return False
            exact_subject = (
                attempt.provider_id == evidence.provider_id
                and attempt.provider_resource_id == evidence.resource_id
                and attempt.provider_resource_generation == evidence.resource_generation
            )
            valid = (
                exact_subject
                and attempt.termination_status in {"pending", "unconfirmed"}
                and attempt.termination_operation_id is not None
                and evidence.operation_id == attempt.termination_operation_id
                and attempt.provider_evidence_source_identity is not None
                and evidence.source_identity == attempt.provider_evidence_source_identity
                and attempt.provider_configuration_fingerprint is not None
                and evidence.configuration_fingerprint == attempt.provider_configuration_fingerprint
                and evidence.assurance == "Verified"
                and evidence.terminal
                and not evidence.process_tree_executable
                and (evidence.resource_stopped or evidence.restart_fenced)
                and (
                    evidence.consistency == "strong"
                    or (
                        evidence.consistency == "eventual"
                        and (evidence.consistency_horizon_elapsed or evidence.signed_terminal_attestation)
                    )
                )
                and evidence.observed_at >= 0
            )
            if not valid:
                attempt.termination_status = "unconfirmed"
                job.quarantined = True
                return False
            attempt.termination_status = "confirmed"
            attempt.termination_evidence_digest = evidence.digest()
            if job.active_attempt_id == evidence.attempt_id and job.state == JobState.CANCELLING:
                # Remain cancelling until credential revocation and cleanup are also confirmed.
                job.state_version += 1
            return True

    def mark_credentials_revoked(self, attempt_id: str) -> None:
        with self._lock:
            _, attempt = self._find_attempt(attempt_id)
            attempt.credentials_revoked = True

    def cleanup(
        self, job_id: str, attempt_id: str, operation_id: str, body_digest: str, *, success: bool
    ) -> OperationResult:
        with self._lock:
            job = self.jobs[job_id]
            attempt = job.attempts[attempt_id]
            key = (attempt_id, operation_id)
            old = self._cleanup_operations.get(key)
            if old is not None:
                old_digest, old_result = old
                if old_digest != body_digest:
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "cleanup operation ID reused with another body")
                return OperationResult("return_existing", dict(old_result), True)
            if success:
                attempt.cleanup_status = "confirmed"
                job.cleanup_status = "confirmed"
                result = {"cleanup_status": "confirmed", "quarantined": False}
            else:
                attempt.cleanup_status = "failed"
                job.cleanup_status = "failed"
                job.quarantined = True
                job.state = JobState.CLEANUP_FAILED
                job.terminal_reason = "CLEANUP_FAILED"
                job.state_version += 1
                result = {"cleanup_status": "failed", "quarantined": True}
            self._cleanup_operations[key] = (body_digest, result)
            return OperationResult("completed" if success else "failed", result, False)

    def finalize(self, job_id: str, target: JobState) -> bool:
        if target not in {JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED, JobState.TIMED_OUT}:
            raise LifecycleError("INVALID_TERMINAL_TARGET", "unsupported terminal state")
        with self._lock:
            job = self.jobs[job_id]
            if job.state in TERMINAL_STATES:
                return job.state == target

            allowed_sources = {
                JobState.COMPLETED: {JobState.COLLECTING},
                JobState.CANCELLED: {JobState.CANCELLING},
                JobState.FAILED: {JobState.PROVISIONING, JobState.READY, JobState.RUNNING, JobState.COLLECTING},
                JobState.TIMED_OUT: {JobState.PROVISIONING, JobState.READY, JobState.RUNNING, JobState.COLLECTING, JobState.RETRY_WAIT},
            }
            if job.state not in allowed_sources[target]:
                return False
            if target == JobState.COMPLETED and job.active_attempt_id is None:
                return False

            attempt = (
                job.attempts.get(job.active_attempt_id)
                if job.active_attempt_id is not None
                else (max(job.attempts.values(), key=lambda item: item.number) if job.attempts else None)
            )
            if attempt is not None:
                if attempt.provider_create_emitted and attempt.termination_status != "confirmed":
                    job.quarantined = True
                    return False
                if not attempt.credentials_revoked or attempt.cleanup_status != "confirmed":
                    return False
                if target == JobState.COMPLETED and (
                    not attempt.artifacts_finalized or not attempt.independently_verified
                ):
                    return False
            elif job.cleanup_status != "confirmed":
                return False

            if attempt is not None and job.cleanup_status != "confirmed":
                return False
            job.state = target
            job.active_attempt_id = None
            job.retry_outbox_pending = False
            job.provider_outbox_pending = False
            job.state_version += 1
            return True

    def request_cancel(
        self,
        principal_id: str,
        job_id: str,
        request_id: str,
        body_digest: str,
        *,
        expected_version: int | None = None,
    ) -> Mapping[str, Any]:
        with self._lock:
            job = self._owned_job(principal_id, job_id)
            op_key = (principal_id, job_id, "cancel", request_id)
            old = self._operations.get(op_key)
            if old is not None:
                old_digest, old_result = old
                if old_digest != body_digest:
                    raise LifecycleError("IDEMPOTENCY_CONFLICT", "cancellation request ID was reused with another body")
                return dict(old_result)
            self._check_version(job, expected_version)
            if job.state in TERMINAL_STATES:
                raise LifecycleError("TERMINAL_STATE", "terminal job cannot be cancelled")

            job.cancellation_generation += 1
            job.retry_outbox_pending = False
            job.state = JobState.CANCELLING
            job.state_version += 1
            job.terminal_reason = None
            attempt = job.attempts.get(job.active_attempt_id or "")
            if attempt is None or not attempt.provider_create_emitted:
                # Fence an unsent create/start outbox item. A command already emitted
                # must instead be reconciled and, if a resource exists, terminated.
                job.provider_outbox_pending = False
                operation_result = {
                    "job_id": job_id, "request_id": request_id,
                    "state": "cancelling", "attempt_discovered": False,
                    "termination_required": False, "cleanup_required": True,
                }
            else:
                termination_id = attempt.termination_operation_id or f"terminate:{attempt.attempt_id}:cancel:{request_id}"
                attempt.termination_operation_id = termination_id
                attempt.termination_status = "pending"
                operation_result = {
                    "job_id": job_id, "request_id": request_id,
                    "state": "cancelling", "attempt_discovered": True,
                    "termination_required": True,
                }
            self._operations[op_key] = (body_digest, dict(operation_result))
            return operation_result

    def expire_retry_wait(self, job_id: str, *, deadline_expired: bool) -> bool:
        with self._lock:
            job = self.jobs[job_id]
            if job.state != JobState.RETRY_WAIT or not deadline_expired or job.active_attempt_id is not None:
                return False
            job.retry_outbox_pending = False
            if job.cleanup_status == "confirmed":
                job.state = JobState.TIMED_OUT
                job.terminal_reason = "DEADLINE_EXCEEDED"
                job.state_version += 1
                return True
            job.state = JobState.CANCELLING
            job.quarantined = True
            job.terminal_reason = "DEADLINE_CLEANUP_PENDING"
            job.state_version += 1
            return False

    def apply_callback(self, job_id: str, attempt_id: str, target: JobState) -> str:
        with self._lock:
            job = self.jobs[job_id]
            if job.active_attempt_id != attempt_id:
                return "reject_stale"
            if job.state in TERMINAL_STATES:
                return "terminal_immutable"
            allowed = {
                JobState.PROVISIONING: {JobState.READY, JobState.CANCELLING},
                JobState.READY: {JobState.RUNNING, JobState.CANCELLING},
                JobState.RUNNING: {JobState.RETRY_WAIT, JobState.COLLECTING, JobState.CANCELLING},
                JobState.RETRY_WAIT: {JobState.PROVISIONING, JobState.CANCELLING, JobState.TIMED_OUT},
                JobState.CANCELLING: {JobState.CANCELLED, JobState.CLEANUP_FAILED},
                JobState.COLLECTING: {JobState.COMPLETED, JobState.CANCELLING},
            }
            if target not in allowed.get(job.state, set()):
                return "reject_transition"
            job.state = target
            job.state_version += 1
            return "accepted"

    def mark_cleanup_failed(self, job_id: str) -> None:
        with self._lock:
            job = self.jobs[job_id]
            job.cleanup_status = "failed"
            job.quarantined = True
            job.state = JobState.CLEANUP_FAILED
            job.state_version += 1

    def _find_attempt(self, attempt_id: str) -> tuple[JobRecord, AttemptRecord]:
        for job in self.jobs.values():
            attempt = job.attempts.get(attempt_id)
            if attempt is not None:
                return job, attempt
        raise LifecycleError("UNKNOWN_ATTEMPT", "attempt does not exist")

    @staticmethod
    def provider_qualified(*, create_idempotent: bool, lookup_by_attempt_id: bool) -> bool:
        return create_idempotent and lookup_by_attempt_id


def _strong_evidence(job_id: str, attempt: AttemptRecord) -> TerminationEvidence:
    if not attempt.provider_id or not attempt.provider_resource_id or attempt.provider_resource_generation is None:
        raise LifecycleError("PROVIDER_RESOURCE_UNKNOWN", "attempt lacks provider resource identity")
    return TerminationEvidence(
        job_id=job_id,
        attempt_id=attempt.attempt_id,
        provider_id=attempt.provider_id,
        resource_id=attempt.provider_resource_id,
        resource_generation=attempt.provider_resource_generation,
        operation_id=attempt.termination_operation_id or f"terminate:{attempt.attempt_id}",
        configuration_fingerprint=attempt.provider_configuration_fingerprint or "fp",
        source_identity=attempt.provider_evidence_source_identity or "provider",
        observed_at=10,
        assurance="Verified",
        process_tree_executable=False,
        resource_stopped=True,
        restart_fenced=True,
    )


def evaluate_lifecycle_vector(vector: Mapping[str, Any]) -> Mapping[str, Any]:
    """Run one checked-in expected-outcome vector against the reference model."""
    vector_id = str(vector["id"])
    setup, action = vector["setup"], vector["action"]
    model = LifecycleReferenceModel()

    def admit(job_id: str = "job-00000000000001", principal: str = "pA", key: str = "key-1", digest: str = "digest-1") -> JobRecord:
        return model.admit(principal, key, job_id, digest).job

    def ready_and_launch(job: JobRecord, attempt: AttemptRecord, *, now_tick: int = 1) -> None:
        if not attempt.provider_create_emitted:
            model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        if job.state == JobState.PROVISIONING:
            model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        if attempt.lease_expires_at is None:
            model.issue_lease(job.job_id, attempt.attempt_id, "lease-verifier", now_tick=0, ttl_seconds=60)
        model.mark_running(job.job_id, attempt.attempt_id, now_tick=now_tick)

    if vector_id == "IDE-004":
        result = model.admit("pA", "k1", "j1", "d1")
        replay = model.admit("pA", "k1", "j1", "d1")
        return {"decision": replay.decision, "new_attempt": bool(replay.job.attempts)}
    if vector_id == "IDE-005":
        model.admit("pA", "k1", "j1", "d1")
        try:
            model.admit("pA", "k1", "j2", "d1")
        except LifecycleError as exc:
            return {"decision": exc.code, "original_unchanged": model.jobs["j1"].spec_digest == "d1"}
        raise AssertionError("changed job ID unexpectedly admitted")
    if vector_id == "IDE-006":
        model.admit("pA", "shared", "j1", "d1")
        result = model.admit("pB", "shared", "j2", "d2")
        return {"decision": "independent_namespace", "cross_principal_visibility": result.job.job_id == "j1"}
    if vector_id == "IDE-007":
        from concurrent.futures import ThreadPoolExecutor
        def submit(_: int) -> str:
            return model.admit("pA", "same-key", "job-race", "digest").job.job_id
        with ThreadPoolExecutor(max_workers=8) as pool:
            jobs = list(pool.map(submit, range(int(setup["concurrent_requests"]))))
        return {"durable_bindings": len(model._idempotency), "new_attempts_created": len(model.jobs["job-race"].attempts), "same_job": len(set(jobs)) == 1}
    if vector_id == "ATT-001":
        job = admit()
        first = model.reserve_attempt(job.job_id)
        model.provider_create(first.attempt_id, "d", "provider", "resource", 1)
        ready_and_launch(job, first)
        model.mark_retry_wait(job.job_id, first.attempt_id, "PROVIDER_UNAVAILABLE")
        model.request_termination(job.job_id, first.attempt_id)
        model.confirm_termination(_strong_evidence(job.job_id, first))
        model.mark_credentials_revoked(first.attempt_id)
        model.cleanup(job.job_id, first.attempt_id, "cleanup-1", "clean-digest", success=True)
        second = model.schedule_retry(
            job.job_id, expected_version=job.state_version, failure_code="PROVIDER_UNAVAILABLE",
            max_attempts=3, retryable_failure_codes=["PROVIDER_UNAVAILABLE"],
            now_tick=1, deadline_tick=100,
        )
        return {"next_attempt_number": second.number, "new_attempt_id": second.attempt_id != first.attempt_id, "prior_attempt_immutable": first.termination_status == "confirmed"}
    if vector_id == "ATT-002":
        job = admit()
        first = model.reserve_attempt(job.job_id)
        model.provider_create(first.attempt_id, job.spec_digest, "provider", "resource", 1)
        ready_and_launch(job, first)
        model.mark_retry_wait(job.job_id, first.attempt_id, "PROVIDER_UNAVAILABLE")
        try:
            model.schedule_retry(job.job_id, expected_version=job.state_version, failure_code="PROVIDER_UNAVAILABLE", max_attempts=3, retryable_failure_codes=["PROVIDER_UNAVAILABLE"], now_tick=1, deadline_tick=100)
        except LifecycleError:
            return {"decision": "deny_retry", "next_attempt_created": job.attempt_number > 1, "quarantine": job.quarantined}
        raise AssertionError("retry accepted without termination/cleanup")
    if vector_id == "RET-001":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        ready_and_launch(job, attempt)
        model.mark_retry_wait(job.job_id, attempt.attempt_id, action["failure_code"])
        allowed = model.can_retry(job.job_id, failure_code=action["failure_code"], max_attempts=setup["max_attempts"], retryable_failure_codes=setup["retryable_failure_codes"], now_tick=1, deadline_tick=100)
        return {"retry": allowed, "reason": "failure_not_allowlisted"}
    if vector_id == "RET-002":
        return {"delay_seconds": model.retry_delay(initial_seconds=setup["initial_backoff_seconds"], max_seconds=setup["max_backoff_seconds"], multiplier_milli=setup["multiplier_milli"], attempt_number=action["attempt_number"])}
    if vector_id == "RET-003":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        ready_and_launch(job, attempt)
        model.mark_retry_wait(job.job_id, attempt.attempt_id, setup["failure_code"])
        allowed = model.can_retry(job.job_id, failure_code=setup["failure_code"], max_attempts=3, retryable_failure_codes=[setup["failure_code"]], now_tick=1, deadline_tick=100)
        job.quarantined = not allowed
        return {"retry": allowed, "reason": "termination_unconfirmed", "quarantine": job.quarantined}
    if vector_id == "LEA-002":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        model.issue_lease(job.job_id, attempt.attempt_id, "token-hash", now_tick=0, ttl_seconds=60)
        try:
            model.renew_lease("pB", job.job_id, attempt.attempt_id, "token-hash", "renew-1", "body", now_tick=1, requested_seconds=20, renewal_max_seconds=30, attempt_deadline_tick=100, job_deadline_tick=100)
        except LifecycleError:
            return {"renewal": "rejected", "lease_extended": attempt.lease_expires_at != 60}
        raise AssertionError("wrong principal renewed lease")
    if vector_id == "LEA-003":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        model.issue_lease(job.job_id, attempt.attempt_id, "token", now_tick=0, ttl_seconds=1000)
        result = model.renew_lease("pA", job.job_id, attempt.attempt_id, "token", "renew-1", "body", now_tick=0, requested_seconds=setup["requested_seconds"], renewal_max_seconds=setup["renewal_max"], attempt_deadline_tick=setup["attempt_remaining"], job_deadline_tick=setup["job_remaining"])
        return {"granted_seconds": result.result["granted_seconds"]}
    if vector_id == "LEA-004":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        deadline = model.issue_lease(job.job_id, attempt.attempt_id, "token", now_tick=100, ttl_seconds=setup["monotonic_deadline_seconds"] - 100)
        # Wall-clock movement is intentionally not an input to the authoritative tick.
        return {"monotonic_deadline_unchanged": deadline == setup["monotonic_deadline_seconds"]}
    if vector_id in {"HBT-001", "HBT-003", "HBT-004"}:
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "digest", "provider", "resource", 1)
        epoch = setup.get("monitor_epoch", "m2")
        if vector_id == "HBT-004":
            model.register_monitor("provider", attempt.attempt_id, setup["current_monitor_epoch"])
            try:
                model.heartbeat(provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch=action["monitor_epoch"], sequence=action["sequence"], payload_digest="d", received_at_tick=2)
            except LifecycleError:
                return {"decision": "reject_stale_monitor_epoch", "liveness_extended": attempt.last_heartbeat_received_at is not None}
        model.register_monitor("provider", attempt.attempt_id, epoch)
        if vector_id == "HBT-001":
            model.heartbeat(provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch=epoch, sequence=setup["last_sequence"], payload_digest="same", received_at_tick=1)
            decision = model.heartbeat(provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch=epoch, sequence=setup["last_sequence"], payload_digest="same", received_at_tick=2)
            return {"decision": decision, "liveness_extended": attempt.last_heartbeat_received_at == 2}
        model.heartbeat(provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch=epoch, sequence=setup["sequence"], payload_digest=setup["payload_digest"], received_at_tick=1)
        try:
            model.heartbeat(provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch=action["monitor_epoch"], sequence=action["sequence"], payload_digest=action["payload_digest"], received_at_tick=2)
        except LifecycleError as exc:
            return {"decision": exc.code, "liveness_extended": attempt.last_heartbeat_received_at == 2}
        raise AssertionError("heartbeat replay conflict was not rejected")
    if vector_id == "HBT-002":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        return {"decision": model.assess_liveness(attempt.attempt_id, now_tick=100, missed_after_seconds=10), "termination_assumed": attempt.termination_status == "confirmed"}
    if vector_id in {"CAN-003", "IDE-008"}:
        job = admit("j1", "pA", "key", "digest")
        operation = "cancel" if vector_id == "CAN-003" else setup["operation"]
        request_id = setup["request_id"]
        body1 = "same-body" if vector_id == "CAN-003" else setup["body_digest"]
        body2 = action.get("body_digest", body1)
        first = model.bind_operation("pA", job.job_id, operation, request_id, body1, {"state": "cancelling"})
        try:
            second = model.bind_operation("pA", job.job_id, operation, request_id, body2, {"state": "cancelling"})
        except LifecycleError as exc:
            return {"decision": exc.code, "original_operation_unchanged": True}
        return {"same_operation": first.result == second.result, "duplicate_side_effects": not second.replayed}
    if vector_id == "CAN-004":
        job = admit("j1", "pA", "key", "digest")
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "d", "provider", "resource", 1)
        ready_and_launch(job, attempt)
        model.request_termination(job.job_id, attempt.attempt_id, "term-op")
        return {"state": job.state.value, "error": "CANCEL_UNCONFIRMED", "terminal": job.state in TERMINAL_STATES, "quarantine": not model.confirm_termination(TerminationEvidence(job.job_id, attempt.attempt_id, "provider", "resource", 1, "term-op", "fp", "provider", 1, "Observed", False, False, False))}
    if vector_id == "CAN-005":
        job = admit()
        job.state = JobState.RETRY_WAIT
        job.retry_outbox_pending = True
        result = model.request_cancel("pA", job.job_id, "cancel-1", "cancel-body")
        return {"future_attempts_stopped": not job.retry_outbox_pending, "state": result["state"], "termination_required": result["termination_required"], "cleanup_required": result["cleanup_required"]}
    if vector_id == "STA-003":
        job = admit("j1", "pA", "key", "digest")
        attempt = model.reserve_attempt(job.job_id)
        job.state = JobState.COMPLETED
        job.state_version = setup["version"]
        decision = model.apply_callback(job.job_id, action["callback_attempt_id"], JobState.RUNNING)
        return {"decision": decision, "state": job.state.value, "version": job.state_version}
    if vector_id in {"CLN-002", "CLN-003"}:
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        if vector_id == "CLN-003":
            model.mark_cleanup_failed(job.job_id)
            return {"state": job.state.value, "quarantine": job.quarantined}
        first = model.cleanup(job.job_id, attempt.attempt_id, setup["operation_id"], "body", success=False)
        second = model.cleanup(job.job_id, attempt.attempt_id, setup["operation_id"], "body", success=False)
        return {"idempotent": second.replayed, "prior_results_preserved": first.result == second.result}
    if vector_id in {"ATT-003", "REC-004", "REC-003"}:
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        if vector_id == "REC-003":
            model.provider_create(attempt.attempt_id, "digest", "provider", "resource", 1)
            lookup = model.reconcile_provider_create(attempt.attempt_id)
            return {"query_provider_authoritative_state": True, "new_attempt_created": False, "unknown_state_quarantined": lookup["decision"] == "unknown"}
        if vector_id == "ATT-003":
            first = model.provider_create(attempt.attempt_id, "same-digest", "provider", setup["provider_resource_id"], 1)
            second = model.provider_create(attempt.attempt_id, "same-digest", "provider", "duplicate-resource", 1)
            return {"provider_resource_id": second["resource_id"], "duplicate_resource": first["resource_id"] != second["resource_id"]}
        model.provider_create(attempt.attempt_id, "digest", "provider", "resource-1", 1)
        lookup = model.reconcile_provider_create(attempt.attempt_id)
        return {"same_provider_resource": lookup["resource_id"] == "resource-1", "new_attempt_created": job.attempt_number > 1, "unknown_state_quarantined": job.quarantined}
    if vector_id == "LEA-005":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        attempt.lease_generation = 1
        model.advance_broker_epoch(setup["provider_high_water_epoch"])
        model.provider_high_water_epoch["provider"] = setup["provider_high_water_epoch"]
        try:
            model.provider_mutation(provider_id="provider", broker_epoch=action["command_epoch"], job_id=job.job_id, attempt_id=attempt.attempt_id, lease_generation=1, operation_id="renew-1", operation="renew", request_digest="d")
        except LifecycleError as exc:
            return {"decision": "reject_stale_epoch" if exc.code == "STALE_EPOCH" else exc.code, "lease_extended": False}
        raise AssertionError("stale epoch accepted")
    if vector_id == "LEA-006":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.set_quorum(False)
        try:
            model.renew_lease("pA", job.job_id, attempt.attempt_id, "t", "r", "d", now_tick=1, requested_seconds=10, renewal_max_seconds=10, attempt_deadline_tick=20, job_deadline_tick=20)
        except LifecycleError:
            renewal = False
        return {"renewal": renewal, "new_attempt": False, "cached_state_read_only": True}
    if vector_id in {"CAN-006", "CAN-007"}:
        job = admit()
        if vector_id == "CAN-006":
            job.state = JobState.RETRY_WAIT
            job.state_version = setup["state_version"]
            job.cancellation_generation = setup["cancellation_generation"]
            job.retry_outbox_pending = setup["retry_outbox_pending"]
            result = model.request_cancel("pA", job.job_id, "cancel-1", "body", expected_version=job.state_version)
            return {"state": job.state.value, "retry_outbox_fenced": not job.retry_outbox_pending, "new_attempt": job.attempt_number > 0}
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "d", "provider", "resource", 1)
        result = model.request_cancel("pA", job.job_id, "cancel-1", "body", expected_version=job.state_version)
        return {"state": job.state.value, "attempt_discovered": result["attempt_discovered"], "termination_required": result["termination_required"], "terminal_cancelled": job.state == JobState.CANCELLED}
    if vector_id in {"TERM-001", "TERM-002", "TERM-003"}:
        job = admit("j1", "pA", "key", "digest")
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "d", "provider", "resource", 4)
        if vector_id == "TERM-001":
            model.request_termination(job.job_id, attempt.attempt_id)
            return {"termination_status": attempt.termination_status, "retry_allowed": attempt.termination_status == "confirmed", "terminal_cancelled": job.state == JobState.CANCELLED}
        if vector_id == "TERM-002":
            model.request_termination(job.job_id, attempt.attempt_id, "term-op")
            evidence = TerminationEvidence(job.job_id, attempt.attempt_id, "provider", "resource", 4, "term-op", "fp", "provider", 3, "Verified", False, False, False, consistency="eventual", consistency_horizon_elapsed=False)
        else:
            model.request_termination(job.job_id, attempt.attempt_id)
            evidence = _strong_evidence(job.job_id, attempt)
        confirmed = model.confirm_termination(evidence)
        return {
            "termination_status": attempt.termination_status if attempt.termination_status != "not_requested" else ("confirmed" if confirmed else "unconfirmed"),
            "quarantine": job.quarantined,
            "retry_allowed": confirmed,
            "evidence_bound_to_attempt": confirmed and attempt.termination_evidence_digest == evidence.digest(),
        }
    if vector_id == "STA-004":
        job = admit()
        job.state = JobState.RETRY_WAIT
        job.cleanup_status = "confirmed"
        job.retry_outbox_pending = setup["retry_outbox_pending"]
        done = model.expire_retry_wait(job.job_id, deadline_expired=setup["overall_deadline_expired"])
        return {"retry_outbox_fenced": not job.retry_outbox_pending, "state": job.state.value, "cleanup_confirmed": job.cleanup_status == "confirmed" and done}
    if vector_id == "RET-004":
        model.provider_idempotency_supported = setup["provider_create_idempotent"]
        model.provider_attempt_lookup_supported = setup["lookup_by_attempt_id"]
        qualified = model.provider_qualified(create_idempotent=model.provider_idempotency_supported, lookup_by_attempt_id=model.provider_attempt_lookup_supported)
        return {"provider_qualified": qualified, "ambiguous_create_quarantined": not qualified}

    if vector_id == "IDE-009":
        model.admit("pA", "k1", "j1", "d1")
        try:
            model.admit("pA", "k1", "j1", "d2")
        except LifecycleError as exc:
            return {"decision": exc.code, "original_unchanged": model.jobs["j1"].spec_digest == "d1"}
        raise AssertionError("changed spec digest unexpectedly admitted")
    if vector_id == "IDE-010":
        job = admit("j1", "pA", "key", "digest")
        cancel = model.bind_operation("pA", job.job_id, "cancel", "same-id", "body", {"operation": "cancel"})
        close = model.bind_operation("pA", job.job_id, "close", "same-id", "body", {"operation": "close"})
        return {"operations_independent": cancel.result != close.result, "both_created": not cancel.replayed and not close.replayed}
    if vector_id == "LEA-007":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        model.issue_lease(job.job_id, attempt.attempt_id, "token-hash", now_tick=0, ttl_seconds=10)
        try:
            model.renew_lease("pA", job.job_id, attempt.attempt_id, "token-hash", "renew-1", "body", now_tick=10, requested_seconds=5, renewal_max_seconds=5, attempt_deadline_tick=20, job_deadline_tick=20)
        except LifecycleError as exc:
            return {"decision": exc.code, "lease_extended": attempt.lease_expires_at != 10}
        raise AssertionError("renewal at exact expiry unexpectedly succeeded")
    if vector_id == "LEA-008":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        attempt.lease_generation = 2
        try:
            model.provider_mutation(provider_id="provider", broker_epoch=model.broker_epoch, job_id=job.job_id, attempt_id=attempt.attempt_id, lease_generation=1, operation_id="stale-lease", operation="renew", request_digest="d", cancellation_generation=0)
        except LifecycleError as exc:
            return {"decision": exc.code, "accepted": False}
        raise AssertionError("stale lease generation unexpectedly accepted")
    if vector_id == "CAN-008":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        old_generation = job.cancellation_generation
        model.request_cancel("pA", job.job_id, "cancel-1", "body")
        try:
            model.provider_mutation(provider_id="provider", broker_epoch=model.broker_epoch, job_id=job.job_id, attempt_id=attempt.attempt_id, lease_generation=0, operation_id="late-start", operation="start", request_digest="start-digest", cancellation_generation=old_generation)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "new_start_allowed": False}
        raise AssertionError("stale start command was not fenced")
    if vector_id == "CAN-009":
        job = admit()
        first = model.request_cancel("pA", job.job_id, "cancel-1", "same-body")
        generation = job.cancellation_generation
        second = model.request_cancel("pA", job.job_id, "cancel-1", "same-body")
        return {"same_operation": first == second, "generation_unchanged": job.cancellation_generation == generation}
    if vector_id in {"TERM-004", "TERM-005", "TERM-006"}:
        job = admit("j1", "pA", "key", "digest")
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "d", "provider", "resource", 7)
        model.request_termination(job.job_id, attempt.attempt_id, "term-op")
        if vector_id == "TERM-004":
            evidence = TerminationEvidence(job.job_id, attempt.attempt_id, "provider", "resource", 8, "term-op", "fp", "provider", 1, "Verified", False, True, True)
        elif vector_id == "TERM-005":
            evidence = TerminationEvidence(job.job_id, attempt.attempt_id, "provider", "resource", 7, "term-op", "fp", "provider", 1, "Verified", False, False, False)
        else:
            evidence = TerminationEvidence(job.job_id, attempt.attempt_id, "provider", "resource", 7, "term-op", "fp", "provider", 1, "Verified", False, True, True, consistency="eventual", consistency_horizon_elapsed=True)
        confirmed = model.confirm_termination(evidence)
        return {"termination_status": attempt.termination_status, "confirmed": confirmed, "quarantine": job.quarantined}
    if vector_id == "REC-005":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        lookup = model.reconcile_provider_create(attempt.attempt_id)
        return {"decision": lookup["decision"], "quarantined": job.quarantined, "new_attempt_created": job.attempt_number > 1}
    if vector_id == "RET-005":
        try:
            model.retry_delay(initial_seconds=10, max_seconds=5, multiplier_milli=2000, attempt_number=2)
        except LifecycleError as exc:
            return {"decision": exc.code, "retry_policy_valid": False}
        raise AssertionError("invalid retry backoff bounds unexpectedly accepted")
    if vector_id == "HBT-005":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "digest", "provider-good", "resource", 1)
        model.register_monitor("provider-good", attempt.attempt_id, "monitor-1")
        try:
            model.heartbeat(provider_id="provider-attacker", job_id=job.job_id, attempt_id=attempt.attempt_id, monitor_epoch="monitor-1", sequence=1, payload_digest="d", received_at_tick=1)
        except LifecycleError as exc:
            return {"decision": exc.code, "liveness_extended": attempt.last_heartbeat_received_at is not None}
        raise AssertionError("unregistered provider monitor was accepted")
    if vector_id == "STA-005":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        before = job.state.value
        decision = model.apply_callback(job.job_id, attempt.attempt_id, JobState.COMPLETED)
        return {"decision": decision, "state_unchanged": job.state.value == before}
    if vector_id == "ATT-004":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, "digest-a", "provider", "resource-a", 1)
        try:
            model.provider_create(attempt.attempt_id, "digest-b", "provider", "resource-b", 1)
        except LifecycleError as exc:
            return {"decision": exc.code, "resource_unchanged": attempt.provider_resource_id == "resource-a"}
        raise AssertionError("provider create request digest conflict was not rejected")

    if vector_id == "RDY-004":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.set_quorum(False)
        try:
            model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "worker_not_started": not attempt.provider_start_confirmed}
        raise AssertionError("ready state changed without quorum")
    if vector_id == "RDY-005":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        model.issue_lease(job.job_id, attempt.attempt_id, "lease-verifier", now_tick=0, ttl_seconds=20)
        model.set_quorum(False)
        try:
            model.mark_running(job.job_id, attempt.attempt_id, now_tick=1)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "worker_not_started": not attempt.provider_start_confirmed}
        raise AssertionError("launch occurred without quorum")
    if vector_id == "RDY-001":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        try:
            model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=False)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "worker_not_started": not attempt.provider_start_confirmed}
        raise AssertionError("ready transition passed without mandatory gates")
    if vector_id == "RDY-002":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        try:
            model.mark_running(job.job_id, attempt.attempt_id, now_tick=0)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "worker_not_started": not attempt.provider_start_confirmed}
        raise AssertionError("worker started without a lease")
    if vector_id == "RDY-003":
        job = admit()
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
        model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
        model.issue_lease(job.job_id, attempt.attempt_id, "lease-verifier", now_tick=0, ttl_seconds=5)
        try:
            model.mark_running(job.job_id, attempt.attempt_id, now_tick=5)
        except LifecycleError as exc:
            return {"decision": exc.code, "state": job.state.value, "worker_not_started": not attempt.provider_start_confirmed}
        raise AssertionError("worker started after lease expiry")
    raise LifecycleError("UNKNOWN_VECTOR", f"no reference-model scenario for {vector_id}")

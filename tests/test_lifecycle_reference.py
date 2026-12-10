from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from delegate.lifecycle_reference import (
    JobState,
    LifecycleError,
    LifecycleReferenceModel,
    TerminationEvidence,
    evaluate_lifecycle_vector,
)

ROOT = Path(__file__).resolve().parents[1]
VECTOR_PATH = ROOT / "schemas" / "pebc" / "v0.1.0" / "lifecycle-test-vectors.json"
VECTORS = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))["vectors"]


@pytest.mark.parametrize("vector", VECTORS, ids=lambda item: item["id"])
def test_checked_in_lifecycle_vector_executes(vector):
    actual = evaluate_lifecycle_vector(vector)
    for key, expected in vector["expect"].items():
        assert key in actual, f"{vector['id']} omitted expected result key {key!r}: {actual!r}"
        assert actual[key] == expected, (
            f"{vector['id']} mismatch for {key}: expected {expected!r}, got {actual[key]!r}"
        )


def _seed_retry_wait_model() -> tuple[LifecycleReferenceModel, object, object]:
    model = LifecycleReferenceModel()
    job = model.admit("principal-A", "submit-key", "job-retry-race", "spec-digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(
        attempt.attempt_id, "spec-digest", "provider", "resource-1", 1,
        configuration_fingerprint="sha256:" + ("a" * 64),
        evidence_source_identity="provider-monitor:test",
    )
    model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
    model.issue_lease(job.job_id, attempt.attempt_id, "lease-verifier", now_tick=0, ttl_seconds=60)
    model.mark_running(job.job_id, attempt.attempt_id, now_tick=1)
    model.mark_retry_wait(job.job_id, attempt.attempt_id, "PROVIDER_UNAVAILABLE")
    evidence = TerminationEvidence(
        job_id=job.job_id,
        attempt_id=attempt.attempt_id,
        provider_id="provider",
        resource_id="resource-1",
        resource_generation=1,
        operation_id="termination-op-1",
        configuration_fingerprint="sha256:" + ("a" * 64),
        source_identity="provider-monitor:test",
        observed_at=10,
        assurance="Verified",
        process_tree_executable=False,
        resource_stopped=True,
        restart_fenced=True,
    )
    model.request_termination(job.job_id, attempt.attempt_id, "termination-op-1")
    assert model.confirm_termination(evidence)
    model.mark_credentials_revoked(attempt.attempt_id)
    model.cleanup(job.job_id, attempt.attempt_id, "cleanup-op-1", "cleanup-body", success=True)
    job.retry_outbox_pending = True
    return model, job, attempt


def test_retry_and_cancellation_have_one_compare_and_swap_winner():
    model, job, first_attempt = _seed_retry_wait_model()
    expected_version = job.state_version
    barrier = Barrier(2)

    def try_retry():
        barrier.wait()
        try:
            attempt = model.schedule_retry(
                job.job_id,
                expected_version=expected_version,
                failure_code="PROVIDER_UNAVAILABLE",
                max_attempts=3,
                retryable_failure_codes=["PROVIDER_UNAVAILABLE"],
                now_tick=20,
                deadline_tick=100,
            )
            return ("retry_won", attempt.attempt_id)
        except LifecycleError as exc:
            return ("retry_rejected", exc.code)

    def try_cancel():
        barrier.wait()
        try:
            result = model.request_cancel(
                job.principal_id, job.job_id, "cancel-race-1", "cancel-body",
                expected_version=expected_version,
            )
            return ("cancel_won", result)
        except LifecycleError as exc:
            return ("cancel_rejected", exc.code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        retry_future = pool.submit(try_retry)
        cancel_future = pool.submit(try_cancel)
        retry_result = retry_future.result()
        cancel_result = cancel_future.result()

    # If retry linearized first, cancellation must discover and fence that exact
    # newly reserved attempt. If cancel linearized first, the retry CAS is stale.
    if retry_result[0] == "retry_won":
        assert cancel_result == ("cancel_rejected", "STALE_STATE_VERSION")
        model.request_cancel(job.principal_id, job.job_id, "cancel-after-retry", "cancel-after-body")
    else:
        assert retry_result == ("retry_rejected", "STALE_STATE_VERSION")
        assert cancel_result[0] == "cancel_won"

    assert job.state is JobState.CANCELLING
    assert job.retry_outbox_pending is False
    assert job.cancellation_generation == 1
    assert job.attempt_number in {1, 2}
    assert job.active_attempt_id is None or not job.attempts[job.active_attempt_id].provider_create_emitted
    assert first_attempt.termination_status == "confirmed"


def test_broker_partition_and_epoch_fencing_reject_stale_mutations():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-fence", "digest").job
    attempt = model.reserve_attempt(job.job_id)

    model.set_quorum(False)
    with pytest.raises(LifecycleError, match="quorum") as no_quorum:
        model.provider_mutation(
            provider_id="provider", broker_epoch=1, job_id=job.job_id,
            attempt_id=attempt.attempt_id, lease_generation=0,
            operation_id="op-no-quorum", operation="start", request_digest="d",
        )
    assert no_quorum.value.code == "NO_QUORUM"
    with pytest.raises(LifecycleError) as no_epoch:
        model.advance_broker_epoch(2)
    assert no_epoch.value.code == "NO_QUORUM"

    model.set_quorum(True)
    model.advance_broker_epoch(2)
    with pytest.raises(LifecycleError) as stale:
        model.provider_mutation(
            provider_id="provider", broker_epoch=1, job_id=job.job_id,
            attempt_id=attempt.attempt_id, lease_generation=0,
            operation_id="op-stale-epoch", operation="start", request_digest="d",
        )
    assert stale.value.code == "STALE_EPOCH"


def test_provider_create_replay_after_lost_response_returns_same_resource():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-provider-create", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    first = model.provider_create(attempt.attempt_id, "digest", "provider", "resource-stable", 4)
    replay = model.provider_create(attempt.attempt_id, "digest", "provider", "resource-duplicate", 99)
    lookup = model.reconcile_provider_create(attempt.attempt_id)
    assert first["resource_id"] == replay["resource_id"] == "resource-stable"
    assert lookup["resource_id"] == "resource-stable"
    assert attempt.provider_resource_generation == 4


def test_lease_renewal_replay_is_idempotent_and_exact_expiry_is_denied():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-lease-replay", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(attempt.attempt_id, job.spec_digest, "provider", "resource", 1)
    model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
    model.issue_lease(job.job_id, attempt.attempt_id, "token-verifier", now_tick=0, ttl_seconds=30)

    first = model.renew_lease(
        "p", job.job_id, attempt.attempt_id, "token-verifier", "renew-1", "same-body",
        now_tick=1, requested_seconds=20, renewal_max_seconds=10,
        attempt_deadline_tick=15, job_deadline_tick=12,
    )
    replay = model.renew_lease(
        "p", job.job_id, attempt.attempt_id, "token-verifier", "renew-1", "same-body",
        now_tick=2, requested_seconds=20, renewal_max_seconds=10,
        attempt_deadline_tick=15, job_deadline_tick=12,
    )
    assert first.replayed is False
    assert replay.replayed is True
    assert replay.result == first.result
    assert attempt.lease_expires_at == 11

    with pytest.raises(LifecycleError) as expired:
        model.renew_lease(
            "p", job.job_id, attempt.attempt_id, "token-verifier", "renew-2", "new-body",
            now_tick=12, requested_seconds=1, renewal_max_seconds=1,
            attempt_deadline_tick=20, job_deadline_tick=20,
        )
    assert expired.value.code == "LEASE_EXPIRED"


def test_termination_requires_exact_generation_and_consistency_proof():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-term-proof", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(
        attempt.attempt_id, "digest", "provider", "resource", 3,
        configuration_fingerprint="fingerprint",
        evidence_source_identity="signed-provider-attestation",
    )
    model.request_termination(job.job_id, attempt.attempt_id, "terminal-attestation")

    insufficient = TerminationEvidence(
        job_id=job.job_id, attempt_id=attempt.attempt_id, provider_id="provider",
        resource_id="resource", resource_generation=3, operation_id="delete-op",
        configuration_fingerprint="fingerprint", source_identity="provider-api",
        observed_at=10, assurance="Verified", process_tree_executable=False,
        resource_stopped=False, restart_fenced=False, consistency="eventual",
        consistency_horizon_elapsed=False,
    )
    assert model.confirm_termination(insufficient) is False
    assert attempt.termination_status == "unconfirmed"
    assert job.quarantined is True

    sufficient = TerminationEvidence(
        job_id=job.job_id, attempt_id=attempt.attempt_id, provider_id="provider",
        resource_id="resource", resource_generation=3, operation_id="terminal-attestation",
        configuration_fingerprint="fingerprint", source_identity="signed-provider-attestation",
        observed_at=20, assurance="Verified", process_tree_executable=False,
        resource_stopped=False, restart_fenced=True, consistency="eventual",
        consistency_horizon_elapsed=False, signed_terminal_attestation=True,
    )
    assert model.confirm_termination(sufficient) is True
    assert attempt.termination_status == "confirmed"


def test_heartbeat_duplicate_conflict_and_monitor_epoch_are_distinct():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-heartbeat", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(attempt.attempt_id, "digest", "provider", "resource", 1)
    model.register_monitor("provider", attempt.attempt_id, "monitor-epoch-1")
    assert model.heartbeat(
        provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id,
        monitor_epoch="monitor-epoch-1", sequence=1, payload_digest="payload-1",
        received_at_tick=4,
    ) == "accepted"
    assert model.heartbeat(
        provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id,
        monitor_epoch="monitor-epoch-1", sequence=1, payload_digest="payload-1",
        received_at_tick=5,
    ) == "duplicate_idempotent"
    assert attempt.last_heartbeat_received_at == 4
    with pytest.raises(LifecycleError) as conflict:
        model.heartbeat(
            provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id,
            monitor_epoch="monitor-epoch-1", sequence=1, payload_digest="different",
            received_at_tick=6,
        )
    assert conflict.value.code == "HEARTBEAT_CONFLICT"
    with pytest.raises(LifecycleError) as stale_epoch:
        model.heartbeat(
            provider_id="provider", job_id=job.job_id, attempt_id=attempt.attempt_id,
            monitor_epoch="old-monitor", sequence=2, payload_digest="payload-2",
            received_at_tick=7,
        )
    assert stale_epoch.value.code == "STALE_MONITOR_EPOCH"
    assert attempt.last_heartbeat_received_at == 4



def test_terminal_cancel_rejection_is_stable_across_replay():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-terminal-cancel", "digest").job
    job.state = JobState.COMPLETED
    request_key = ("p", job.job_id, "cancel", "cancel-terminal")

    for _ in range(2):
        with pytest.raises(LifecycleError) as rejected:
            model.request_cancel("p", job.job_id, "cancel-terminal", "same-body")
        assert rejected.value.code == "TERMINAL_STATE"

    assert job.state is JobState.COMPLETED
    assert request_key not in model._operations


def test_finalize_requires_legal_source_and_completed_verification_gates():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-finalize-guards", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(attempt.attempt_id, "digest", "provider", "resource", 1)
    model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
    model.issue_lease(job.job_id, attempt.attempt_id, "lease-hash", now_tick=0, ttl_seconds=60)
    model.mark_running(job.job_id, attempt.attempt_id, now_tick=1)
    model.mark_retry_wait(job.job_id, attempt.attempt_id, "PROVIDER_UNAVAILABLE")
    model.request_termination(job.job_id, attempt.attempt_id, "term-finalize")
    evidence = TerminationEvidence(
        job_id=job.job_id, attempt_id=attempt.attempt_id, provider_id="provider",
        resource_id="resource", resource_generation=1, operation_id="term-finalize",
        configuration_fingerprint="fp", source_identity="provider", observed_at=2,
        assurance="Verified", process_tree_executable=False,
        resource_stopped=True, restart_fenced=True,
    )
    assert model.confirm_termination(evidence)
    model.mark_credentials_revoked(attempt.attempt_id)
    model.cleanup(job.job_id, attempt.attempt_id, "cleanup-finalize", "cleanup-digest", success=True)

    # A previous attempt in retry_wait is not a legal source for completed.
    assert model.finalize(job.job_id, JobState.COMPLETED) is False

    # Even from collecting, success requires finalized artifacts and independent verification.
    job.state = JobState.COLLECTING
    job.active_attempt_id = attempt.attempt_id
    assert model.finalize(job.job_id, JobState.COMPLETED) is False
    attempt.artifacts_finalized = True
    attempt.independently_verified = True
    assert model.finalize(job.job_id, JobState.COMPLETED) is True
    assert job.state is JobState.COMPLETED


def test_provider_create_and_start_enforce_epoch_and_lease_fencing():
    stale_epoch_model = LifecycleReferenceModel()
    stale_epoch_job = stale_epoch_model.admit("p", "k", "job-create-stale-epoch", "digest").job
    stale_epoch_attempt = stale_epoch_model.reserve_attempt(stale_epoch_job.job_id)
    stale_epoch_model.advance_broker_epoch(2)
    with pytest.raises(LifecycleError) as stale_create:
        stale_epoch_model.provider_create(
            stale_epoch_attempt.attempt_id, "digest", "provider", "resource", 1,
            broker_epoch=1, lease_generation=0,
        )
    assert stale_create.value.code == "STALE_EPOCH"
    assert stale_epoch_attempt.provider_create_emitted is False

    start_model = LifecycleReferenceModel()
    job = start_model.admit("p", "k", "job-start-stale-generation", "digest").job
    attempt = start_model.reserve_attempt(job.job_id)
    start_model.provider_create(attempt.attempt_id, "digest", "provider", "resource", 1)
    start_model.mark_ready(job.job_id, attempt.attempt_id, mandatory_gates_passed=True)
    start_model.issue_lease(job.job_id, attempt.attempt_id, "lease-hash", now_tick=0, ttl_seconds=60)
    start_model.provider_high_water_lease_generation[("provider", job.job_id)] = 2
    with pytest.raises(LifecycleError) as stale_start:
        start_model.mark_running(
            job.job_id, attempt.attempt_id, now_tick=1,
            broker_epoch=start_model.broker_epoch, lease_generation=1,
        )
    assert stale_start.value.code == "STALE_LEASE_GENERATION"
    assert attempt.provider_start_confirmed is False
    assert (("provider", job.job_id), 2) == (
        ("provider", job.job_id),
        start_model.provider_high_water_lease_generation[("provider", job.job_id)],
    )


def test_termination_evidence_must_match_operation_source_and_configuration():
    def model_with_expected_profile():
        model = LifecycleReferenceModel()
        job = model.admit("p", "k", "job-term-binding", "digest").job
        attempt = model.reserve_attempt(job.job_id)
        model.provider_create(
            attempt.attempt_id, "digest", "provider", "resource", 2,
            configuration_fingerprint="sha256:" + ("b" * 64),
            evidence_source_identity="trusted-provider-monitor",
        )
        model.request_termination(job.job_id, attempt.attempt_id, "termination-op")
        return model, job, attempt

    def evidence(job, attempt, *, operation_id="termination-op", source="trusted-provider-monitor", fingerprint="sha256:" + ("b" * 64)):
        return TerminationEvidence(
            job_id=job.job_id, attempt_id=attempt.attempt_id, provider_id="provider",
            resource_id="resource", resource_generation=2, operation_id=operation_id,
            configuration_fingerprint=fingerprint, source_identity=source,
            observed_at=5, assurance="Verified", process_tree_executable=False,
            resource_stopped=True, restart_fenced=True,
        )

    for kwargs in (
        {"operation_id": "different-operation"},
        {"source": "other-provider-monitor"},
        {"fingerprint": "sha256:" + ("c" * 64)},
    ):
        model, job, attempt = model_with_expected_profile()
        assert model.confirm_termination(evidence(job, attempt, **kwargs)) is False
        assert attempt.termination_status == "unconfirmed"
        assert job.quarantined is True


def test_monitor_registration_and_heartbeat_are_bound_to_attempt_provider():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-monitor-provider", "digest").job
    attempt = model.reserve_attempt(job.job_id)
    model.provider_create(attempt.attempt_id, "digest", "provider-A", "resource", 1)

    with pytest.raises(LifecycleError) as wrong_registration:
        model.register_monitor("provider-B", attempt.attempt_id, "monitor-1")
    assert wrong_registration.value.code == "PROVIDER_IDENTITY_MISMATCH"

    model.register_monitor("provider-A", attempt.attempt_id, "monitor-1")
    model.set_quorum(False)
    with pytest.raises(LifecycleError) as unavailable_epoch_issuance:
        model.issue_monitor_epoch("provider-A", attempt.attempt_id, "monitor-2")
    assert unavailable_epoch_issuance.value.code == "NO_QUORUM"
    model.set_quorum(True)
    with pytest.raises(LifecycleError) as wrong_heartbeat:
        model.heartbeat(
            provider_id="provider-B", job_id=job.job_id, attempt_id=attempt.attempt_id,
            monitor_epoch="monitor-1", sequence=1, payload_digest="d", received_at_tick=1,
        )
    assert wrong_heartbeat.value.code == "PROVIDER_IDENTITY_MISMATCH"
    assert attempt.last_heartbeat_received_at is None


def test_lease_renewal_idempotency_scope_includes_attempt_id():
    model = LifecycleReferenceModel()
    job = model.admit("p", "k", "job-renew-attempt-scope", "digest").job
    first = model.reserve_attempt(job.job_id)
    model.provider_create(first.attempt_id, "digest", "provider", "resource-1", 1)
    model.mark_ready(job.job_id, first.attempt_id, mandatory_gates_passed=True)
    model.issue_lease(job.job_id, first.attempt_id, "token-1", now_tick=0, ttl_seconds=60)
    first_result = model.renew_lease(
        "p", job.job_id, first.attempt_id, "token-1", "same-renewal-id", "same-body",
        now_tick=1, requested_seconds=20, renewal_max_seconds=20,
        attempt_deadline_tick=100, job_deadline_tick=100,
    )
    assert first_result.replayed is False

    model.request_termination(job.job_id, first.attempt_id, "term-first")
    assert model.confirm_termination(TerminationEvidence(
        job_id=job.job_id, attempt_id=first.attempt_id, provider_id="provider",
        resource_id="resource-1", resource_generation=1, operation_id="term-first",
        configuration_fingerprint="fp", source_identity="provider", observed_at=2,
        assurance="Verified", process_tree_executable=False,
        resource_stopped=True, restart_fenced=True,
    ))
    model.mark_credentials_revoked(first.attempt_id)
    model.cleanup(job.job_id, first.attempt_id, "cleanup-first", "cleanup-digest", success=True)
    job.active_attempt_id = None
    job.state = JobState.RETRY_WAIT
    job.retry_outbox_pending = True

    second = model.reserve_attempt(job.job_id)
    model.provider_create(second.attempt_id, "digest", "provider", "resource-2", 1)
    model.mark_ready(job.job_id, second.attempt_id, mandatory_gates_passed=True)
    model.issue_lease(job.job_id, second.attempt_id, "token-2", now_tick=10, ttl_seconds=60)
    second_result = model.renew_lease(
        "p", job.job_id, second.attempt_id, "token-2", "same-renewal-id", "same-body",
        now_tick=11, requested_seconds=20, renewal_max_seconds=20,
        attempt_deadline_tick=100, job_deadline_tick=100,
    )
    assert second_result.replayed is False
    assert second_result.result["attempt_id"] == second.attempt_id

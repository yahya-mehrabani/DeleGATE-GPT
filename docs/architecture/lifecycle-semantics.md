# PEBC Lifecycle Semantics — P2A-05

- Contract: PEBC 0.1.0-draft
- Status: Proposed semantic baseline; no broker/provider runtime is implemented
- Precondition: ADR-0004 formal approval reported 2026-12-09; approval metadata transcription pending
- Safety: mock-only remains the sole permitted execution mode

## Idempotency

The uniqueness key is the exact pair (authenticated_principal_id, idempotency_key). Principal identity comes from authenticated transport context, never caller-controlled requester_id. First admission atomically binds the pair to (job_id, canonical_spec_digest) before provisioning.

- Same principal/key/job/digest replay returns original job/current state; no duplicate attempt.
- Same principal/key with changed job ID or digest returns IDEMPOTENCY_CONFLICT; original remains unchanged.
- Different principals have independent namespaces and no cross-principal visibility.
- A lost submit response is ambiguous: reconcile with get_job or repeat the exact request. Never mint a new key to force another execution.
- Retain bindings at least as long as jobs, attempts, artifacts and audit records remain addressable.

## Attempt identity and retry

Attempt ID is broker-generated, globally unique and immutable; attempt number starts at 1 and increases monotonically. A restart/relaunch is a new attempt. Each attempt binds spec digest, provider/environment identity, termination evidence, artifacts and cleanup outcome.

Retry policy is immutable in Job Spec: max attempts 1..5, explicit retryable failure-code allowlist, initial/max delay and multiplier in thousandths. Default is one attempt and no retries. Retry requires an allowlisted failure, remaining budget, unexpired deadline, re-approval of the same digest, confirmed termination, credential revocation and successful cleanup. Never retry auth/authz/schema/policy, unsupported requirements, isolation/evidence, cancellation, idempotency conflict, ambiguous outcome, unconfirmed termination, cleanup or credential-revocation failures. Timeout is retryable only if explicitly allowlisted and termination is confirmed.

Backoff is deterministic: min(initial * multiplier^(attempt_number-1), max), multiplier in milli-units, rounded up to whole seconds. No implicit jitter in v0.1.0. Retries preserve job ID/key/digest but create a new attempt ID. Prior artifacts/evidence remain immutable and attempt-scoped.

## Lease and heartbeat

Broker issues a fresh random attempt-bound lease token at readiness; only its hash is persisted. Token is never logged, returned in status, exposed to worker or included in artifacts. Lease authority is broker monotonic time; UTC timestamps are audit/display only.

Renewal binds authenticated principal, job ID, active attempt ID, current token and unique renewal ID. Duplicate renewal ID returns original outcome. Expired, superseded, wrong-attempt or wrong-principal renewals are rejected. Broker clamps requested duration to per-renewal, attempt and absolute job deadline ceilings. No renewal after expiry; no grace period.

Heartbeat is an authenticated provider-monitor observation, not a worker claim. It carries job ID, attempt ID and increasing sequence. Duplicate sequence is idempotent; stale sequence is rejected; gaps are audited. Missed heartbeat triggers suspect state and reconciliation, not assumed termination. Lease expiry initiates termination/quarantine but is not proof the worker stopped.

## Cancellation and states

States: accepted, provisioning, ready, running, retry_wait, cancelling, collecting, and terminal completed, rejected, failed, cancelled, timed_out, cleanup_failed.

- accepted means admission and durable idempotency binding complete, not isolation verified.
- ready requires mandatory pre-start gates; attempt identity and lease exist before launch.
- running begins only after provider-confirmed launch.
- retry_wait has no active worker and returns to provisioning only after previous attempt cleanup gates.
- Cancellation stops future retries and requests termination. Acknowledgement means request accepted only.
- cancelled requires termination confirmation, credential revocation and cleanup. Until then remain cancelling, expose CANCEL_UNCONFIRMED, quarantine and reconcile.
- timed_out requires confirmed termination and cleanup. Deadline expiry alone is not termination.
- completed requires termination, artifact collection, required independent verification, credential revocation and cleanup.
- failed requires confirmed failure and successful cleanup. Cleanup failure yields cleanup_failed.
- cleanup_failed is terminal for caller workflow but remains a security incident: quarantine, revoke credentials or record failure, alert and suspend admission as policy requires.
- State transitions are broker-authoritative, append-only and compare-and-swap protected by monotonic version. Old-attempt callbacks cannot mutate the current attempt or terminal job. Terminal states are immutable.

## Close and reconciliation

close_job is principal-authorized and idempotent. It stops retries, requests cancellation, revokes grants, terminates environments, finalizes/discards artifacts by policy and executes cleanup. Response reports separately: cancellation requested, termination confirmed, credentials revoked, artifacts finalized, cleanup confirmed and quarantine status.

Cleanup actions are idempotent with durable operation IDs. Cleanup retry does not create a worker attempt. After broker restart/provider response loss, reconcile against provider-authoritative state. Missing response is not termination evidence. Unknown/orphan attempts remain quarantined. Never report cancelled/failed/timed_out/completed solely on timeout.

## API/schema and limits

Submit idempotency binds the authenticated principal outside JSON payload. Lease renewal binds attempt ID, renewal ID and requested duration; broker computes expiry with monotonic time. Heartbeat is a distinct authenticated provider-monitor message. Job status exposes attempt number, lease generation and last trusted heartbeat timestamp, never lease token. Retry policy is part of immutable Job Spec and canonical digest.

P0 fixtures check integrity only. P1/P2 require provider implementation and disposable target. No provider test, cancellation experiment or termination test has run.

## Open decisions

Transport authentication/principal format; durable uniqueness store and retention; provider heartbeat cadence/threshold/trust root; lease maxima and deadline derivation; close response wire shape and artifact policy; retry allowlist by worker family/cost budget; monotonic timer behavior across broker failover. Unknown mandatory enforcement blocks real dispatch.

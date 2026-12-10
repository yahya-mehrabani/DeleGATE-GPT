# PEBC Lifecycle Semantics — P2A-05

- Contract: PEBC 0.1.0-draft
- Status: Reviewed draft; remediation required before P2A-05 can pass
- Review record: docs/architecture/lifecycle-independent-review.md
- Precondition: ADR-0004 formal approval reported 2026-12-09; attributable approval metadata transcription pending
- Safety: mock-only remains the sole permitted execution mode

## 1. Idempotency and transactional admission

The submit uniqueness key is the exact pair (authenticated_principal_id, idempotency_key). Principal identity comes from authenticated transport context, never caller-controlled requester_id. First admission atomically binds the pair to (job_id, canonical_spec_digest) before provisioning.

- Same principal/key/job/digest replay returns the original job/current state; no duplicate attempt.
- Same principal/key with changed job ID or digest returns IDEMPOTENCY_CONFLICT; original remains unchanged.
- Different principals have independent namespaces and no cross-principal visibility.
- Admission transaction writes the idempotency binding, job record, attempt reservation (when created) and provider outbox intent atomically. Provider calls occur only from the durable outbox after commit.
- attempt_id is the provider-side idempotency key for create/start. Outbox redelivery must resolve to the same external provider resource. If the provider cannot deduplicate and authoritatively query by attempt_id/operation_id, ambiguous outcomes are quarantined and that provider cannot qualify for real dispatch.
- A lost submit/provider response is ambiguous: reconcile using authenticated get_job and provider lookup by the same attempt/operation IDs. Never mint a new key or attempt to force another execution.
- Cancellation, close and lease renewal have operation-specific request IDs. Their namespace is (principal, job_id, operation, request_id). Same request ID plus same canonical request digest returns original result; same ID with a different digest returns IDEMPOTENCY_CONFLICT.
- Retain bindings at least as long as jobs, attempts, artifacts and audit records remain addressable. No automatic key reuse within that retention horizon.

## 2. Attempt identity and retry

Attempt ID is broker-generated, globally unique and immutable; attempt number starts at 1 and increases monotonically. A restart/relaunch is a new attempt. Each attempt binds spec digest, provider/environment identity and generation, provider operation IDs, termination evidence, artifacts and cleanup outcome.

Retry policy is immutable in Job Spec: max attempts 1..5, explicit retryable failure-code allowlist, initial/max delay and multiplier in thousandths. Default is one attempt and no retries. Retry requires an allowlisted failure, remaining attempt budget, unexpired deadline, re-approval of the same digest, confirmed termination, credential revocation and successful cleanup. Never retry auth/authz/schema/policy failures, unsupported requirements, isolation/evidence failures, cancellation, idempotency conflict, ambiguous outcome, unconfirmed termination, cleanup or credential-revocation failures. Timeout is retryable only if explicitly allowlisted and termination is confirmed.

Backoff is deterministic: min(initial * (multiplier_milli / 1000)^(attempt_number-1), max), rounded up to whole seconds. No implicit jitter in v0.1.0. Retries preserve job ID/key/digest but create a new attempt ID. Prior artifacts/evidence remain immutable and attempt-scoped.

## 3. Lease, broker failover and fencing

- Lease tokens are random, attempt-bound, at least 256 bits of entropy; only a verifier/hash is stored. Never log, return in status, expose to worker or include in artifacts.
- A monotonic clock is process-local and cannot be carried across broker restart/failover. It is not a durable lease authority.
- A linearizable/quorum-backed store owns lease records, broker_epoch and per-job lease_generation. Epoch increases atomically on leadership change. Renewals/state transitions use compare-and-swap against epoch and state version.
- Every provider mutation includes the current authenticated fencing tuple (broker_epoch, job_id, attempt_id, lease_generation, operation_id, spec_digest). Provider adapter durably rejects stale epoch/generation and records its high-water mark.
- If a broker loses quorum, it cannot admit, launch, renew, schedule retry or issue provider mutations. Cached state is stale/read-only. No node may infer expiry from a local clock after failover.
- New leader first fences the prior epoch and reconciles every non-terminal attempt. It cannot retry until the prior attempt is authoritatively terminated and cleaned. No proof means quarantine.
- UTC timestamps are audit/display values. Wall-clock jumps cannot extend leases/deadlines. Provider/store authoritative TTL plus conservative local scheduling is required; uncertainty fails closed.

## 4. Heartbeat

Heartbeat is a distinct authenticated provider-monitor observation, never a worker-originated assertion. Its identity is bound to provider instance, job, attempt and broker-issued monitor epoch. Sequence increases monotonically within epoch.

- Same epoch/sequence and same payload digest is duplicate-idempotent.
- Same sequence with a different payload digest is a conflict.
- Lower sequence or stale monitor epoch is rejected.
- Gaps are retained as audit evidence; a gap does not prove death.
- Heartbeat does not renew a lease and does not prove termination. Missing heartbeat causes suspect state and reconciliation only.
- Broker receipt time drives freshness; provider observed_at is evidence metadata, not trusted as the sole clock.

## 5. Retry/cancellation race and state machine

Retry scheduling and cancellation are serialized through a durable compare-and-swap on state_version and cancellation_generation.

- If cancellation wins, all unsent retry outbox entries are fenced and cannot start.
- If retry provisioning wins first, cancellation increments cancellation_generation, fences later start commands, discovers the in-flight attempt and terminates/reconciles it. State remains cancelling until termination and cleanup gates pass.
- Provider mutation commands include cancellation_generation; stale start commands are rejected after the provider/adapter observes a newer generation.
- Outbox delivery is at-least-once; provider operations are idempotent by attempt_id/operation_id.

States: accepted, provisioning, ready, running, retry_wait, cancelling, collecting, and terminal completed, rejected, failed, cancelled, timed_out, cleanup_failed.

- accepted means admission and durable idempotency/outbox binding complete, not isolation verified.
- ready means mandatory pre-start gates passed; attempt identity and lease exist before provider start.
- running begins only after provider-confirmed launch.
- retry_wait has no active worker and may transition to provisioning only after prior-attempt termination, credential revocation, cleanup and policy reapproval.
- Cancellation acknowledgement means request accepted only. cancelled requires attempt-bound termination evidence, credential revocation and successful cleanup. Until then remain cancelling, expose CANCEL_UNCONFIRMED and quarantine.
- timed_out requires confirmed termination and cleanup when an attempt exists. A retry_wait job with no active attempt may time out only after scheduled retries are suppressed and cleanup is confirmed.
- completed requires termination, bounded artifact collection, required independent verification, credential revocation and successful cleanup.
- failed requires confirmed failure and successful cleanup when no retry remains. Cleanup failure yields cleanup_failed.
- cleanup_failed is terminal for caller workflow but remains an active security incident: quarantine, revoke credentials or record revocation failure, alert and suspend admission as policy requires.
- State transitions are broker-authoritative, append-only and compare-and-swap protected by monotonic state_version and cancellation_generation. Old-attempt callbacks cannot mutate the active attempt or terminal job. Terminal states are immutable.

## 6. Termination confirmation criteria

A termination request is not termination. The following are explicitly insufficient by themselves: HTTP 202/Accepted, successful submission of a delete operation, signal delivery, guest shutdown request, timeout, lost heartbeat, worker self-report or a 404 from an eventually consistent resource list.

Confirmation MUST be attempt-bound and include job_id, attempt_id, provider_id, provider_resource_id, provider_resource_generation, termination_operation_id, provider event/read reference, source identity, observation timestamp, configuration fingerprint and assurance. The provider-specific evidence profile must establish that the exact worker process tree can no longer execute and the environment is stopped/destroyed or irreversibly fenced against restart. A resource name reused for a later generation cannot satisfy earlier termination proof.

For eventually consistent providers, a single negative read is not proof. Require a documented consistency horizon plus confirmation procedure or an authenticated signed terminal attestation. Otherwise termination_status stays unconfirmed, job remains cancelling/quarantined, and no retry/resource reuse is allowed.

## 7. Close, cleanup and reconciliation

close_job is principal-authorized and idempotent. request_id is required and bound to the canonical operation body. Same ID/body returns the original result; changed body under the same ID conflicts.

Close result reports separately: cancellation requested, termination status/evidence, credentials revoked, artifacts finalized, cleanup confirmed and quarantine status. Never collapse these into one success boolean.

Cleanup actions are idempotent with durable operation IDs. Cleanup retries do not create a worker attempt. After broker restart/provider response loss, reconcile against provider-authoritative state by attempt_id/operation_id. Missing response is not proof of termination. Unknown/orphan attempts remain quarantined. Never report cancelled/failed/timed_out/completed solely on timeout.

## 8. API/schema consistency

cancel_job and close_job require request_id; get_job and collect_artifacts require request_id for auditable request correlation. Reusing an operation request ID with a different canonical body is IDEMPOTENCY_CONFLICT. Lease renewal binds attempt_id, renewal_id and requested_duration_seconds; same renewal ID with changed body conflicts.

Heartbeat schema includes monitor_epoch. job_status exposes broker_epoch, lease_generation, termination_status, termination_evidence_ids and cleanup_status; it never exposes lease token. Provider authenticated transport identity is outside the JSON payload.

## 9. Conformance status and open items

The review adds IDE-008, ATT-003, REC-004, CAN-006..007, LEA-005..006, HBT-003..004, TERM-001..003 and STA-004/RET-004. Their JSON fixtures define expected outcomes only. P0 reference-model tests must be added before the design review can pass; P1/P2 provider tests remain NOT RUN.

Open implementation-profile decisions remain: transport identity format; quorum store and epoch issuance; provider enforcement of fencing; idempotent create/start and authoritative lookup; heartbeat monitor identity/epoch lifecycle; provider-specific termination proof and consistency guarantees; lease duration/clock-drift margins; cleanup/revocation guarantees. An unsupported or unproven mandatory control blocks provider qualification and real dispatch.


## 10. P2A-05B — Executable Lifecycle Reference Model

- Implementation: `src/delegate/lifecycle_reference.py`
- Runner: `scripts/run-lifecycle-reference-model.py`
- Tests: `tests/test_lifecycle_reference.py`
- Fixtures: `schemas/pebc/v0.1.0/lifecycle-test-vectors.json`
- CI: [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998)
- Result: **54/54 vectors PASS; 8/8 CI jobs PASS; 111 tests PASS on each of Python 3.11, 3.12 and 3.13.**

The model executes principal-scoped idempotency, job/attempt identity, provider-create replay, retry eligibility/backoff, lease expiry/renewal, broker epoch/quorum fencing, cancellation-generation fencing, heartbeat monitor epochs, retry/cancellation state-version arbitration, termination evidence acceptance, cleanup/quarantine and reconciliation.

### Readiness and launch invariant

A worker launch is modeled as legal only after all of the following hold for the same active attempt:
1. Provider resource creation is recorded.
2. Mandatory pre-start gates pass and the Job transitions from `provisioning` to `ready`.
3. An attempt-bound lease verifier is issued.
4. Launch arrives before lease expiry.
5. The broker still has quorum and the attempt remains active.

The model refuses readiness or launch without quorum. Lease authority is an injected logical tick, not wall-clock time.

### Interpretation

P2A-05B **passes at the offline reference-model level**. This does not mark P2A-05 formally passed. The reference model is in-memory and uses a process-local lock. It does not prove a distributed store is linearizable, an outbox survives crashes, provider fencing is enforced, provider idempotency exists, termination evidence is cryptographically authentic, or a real process/resource has stopped.

The P1/P2 labels on seven vectors preserve provider-conformance classification; executing them against the offline model is not P1/P2 provider testing. Independent human re-review and provider-specific failure-injection remain required.


## P2A-05C adversarial re-review remediation

The 2026-12-10 re-review findings RVR-001..RVR-007 were remediated in the reference model, regression suite, Contract and Schema:

- Terminal cancellation checks terminal state before recording an accepted idempotency outcome; rejected cancellation replay remains a rejection.
- Finalization is guarded by target-specific source states and validates the exact latest attempt; `completed` requires collecting state, attempt-bound termination, credential revocation, cleanup, finalized artifacts and independent verification.
- Provider create and start both pass through provider fencing checks. The model tracks provider high-water broker epochs and per-provider/per-job lease generations.
- Termination evidence must match the persisted termination operation ID, provider configuration fingerprint and authorized source identity associated with the attempt.
- Monitor registration and heartbeat receipt enforce the attempt's provider identity.
- Lease renewal idempotency is scoped by principal, job, attempt and renewal ID.
- Schema defines `collect_artifacts_request`, includes it in the message union and restricts v0.1.0-draft network transport to TCP. Future UDP support requires a reviewed, versioned extension.

Regression evidence: 117 unit tests pass on Python 3.11/3.12/3.13; all 54 lifecycle vectors pass in the offline reference model; both Draft 2020-12 validators pass. This remains model/software evidence, not provider qualification or independent human approval.


### Additional monitor and error-vocabulary closure

Monitor epoch creation is broker control-plane state: the reference model exposes `issue_monitor_epoch`, requires quorum, and binds issuance to the active attempt's recorded provider. Heartbeat recording also fails closed without quorum and rejects a provider identity that does not match the attempt. The older `register_monitor` method is retained only as a compatibility alias to that broker-side issuance path.

The Contract's public lifecycle problem-code vocabulary and Schema enum now include quorum, epoch, state-version, lease-generation, cancellation-generation, heartbeat replay, provider identity and terminal-state outcomes. Test-harness-only codes such as `UNKNOWN_VECTOR` are not public wire codes.

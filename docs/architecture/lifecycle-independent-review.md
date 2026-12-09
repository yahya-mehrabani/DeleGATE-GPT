# Independent Lifecycle Semantics Review — P2A-05

- Reviewed baseline: fc5cd0c15f0c6b5c16273b430d2b4987dd6734a8
- Review date: 2026-12-09
- Scope: PEBC lifecycle semantics, API/schema alignment, conformance catalog and 21 lifecycle expected-outcome fixtures
- Review mode: Separate document-level adversarial review pass; not a third-party human audit or provider test
- Result: CONDITIONAL FAIL — remediation required; P2A-05 remains IN_PROGRESS
- Safety: No broker/provider, container, VM, worker, agent, cancellation operation or hostile workload was executed.

## Executive finding

The lifecycle draft has the right safety intent: idempotency, explicit attempt identity, bounded retry, cancellation distinct from termination, and quarantine on uncertainty. However, the draft as reviewed did not fully close the distributed-systems failure modes that make those statements enforceable. A process-local monotonic lease clock is not sufficient across broker failover; broker-level idempotency alone cannot deduplicate external provider side effects; cancellation can race retry dispatch; and provider-authoritative termination lacked a concrete evidence acceptance rule.

## Findings

### LCR-001 — Critical: lease authority and stale broker fencing across partitions/failover

**Observation:** The draft named the broker monotonic clock as lease authority but left lease/heartbeat behavior under partitions and monotonic timer behavior across failover open. A monotonic clock is process-local; a restarted or newly elected broker cannot compare its reading to the former leader's clock. A stale broker may retain provider connectivity while losing access to the state store.

**Risk:** Overlapping lease holders or a stale broker renewing/starting work can cause concurrent execution, duplicate side effects or unsafe resource reuse.

**Required treatment:** Use a linearizable/quorum-backed lease record; issue strictly increasing broker_epoch and per-job lease_generation using compare-and-swap; include the fencing tuple (broker_epoch, job_id, attempt_id, lease_generation, operation_id, spec_digest) in every provider mutation; require the provider adapter to persist/enforce the highest accepted generation. Without quorum, no admission, launch, renewal or retry. A new leader reconciles and fences old attempts; no replacement attempt before old termination is confirmed.

**Closure evidence:** LEA-005/006 and REC-004; provider contract and failure-injection tests on disposable infrastructure. Design text alone does not qualify a provider.

### LCR-002 — Critical: provider create/start is outside the broker idempotency transaction

**Observation:** The draft bound principal/key/spec to one Job but did not define the crash window between durable broker admission and external provider create/start, nor provider acceptance with a lost response.

**Risk:** Replaying a broker request can create duplicate provider resources or workers even if the Job-level idempotency table is correct.

**Required treatment:** Commit idempotency binding, attempt reservation and provider outbox intent atomically. Use broker-generated attempt_id as provider create/start idempotency key and stable lookup label. Make outbox delivery at-least-once and provider operation idempotent; reconcile by attempt_id/operation_id after uncertain response. If provider cannot deduplicate and authoritatively query an attempt, ambiguous outcomes stay quarantined; provider is ineligible for real dispatch.

**Closure evidence:** IDE-007/008, ATT-003 and REC-004; provider duplicate-create/fault-injection tests.

### LCR-003 — Critical: retry/cancellation race lacks a single linearization point

**Observation:** "Cancellation stops future retries immediately" was not sufficient when a retry worker had already read retry_wait but had not yet emitted a provider create/start request.

**Risk:** A new attempt may start after cancellation is acknowledged, or both retry and cancellation may believe they won.

**Required treatment:** Serialize retry/cancel through durable compare-and-swap over state_version and cancellation_generation. If cancellation wins, fence unsent retry outbox records. If retry provisioning wins first, cancellation discovers and terminates that in-flight attempt; remain cancelling until termination/cleanup is proven. Provider commands carry cancellation_generation and reject stale starts.

**Closure evidence:** CAN-006/007, RET-004 and REC-004; deterministic interleaving and provider race/failure-injection tests.

### LCR-004 — High: termination confirmation lacks a precise evidence predicate

**Observation:** Provider-authoritative status did not state which status, consistency model or evidence makes an attempt terminated. Request acceptance, process signal delivery, missing heartbeat and eventual-list absence can be mistaken for completion.

**Risk:** Retry or cleanup can occur while a prior worker/resource still exists. Resource names may be reused, allowing stale evidence to refer to another generation.

**Required treatment:** Bind evidence to exact job, attempt, provider resource ID and generation, termination operation ID, provider event/read reference, source identity, timestamp and configuration fingerprint. Require authoritative terminal state proving the process tree cannot execute and the environment is stopped/destroyed or irreversibly fenced. Do not accept HTTP 202, signal delivery, guest shutdown request, timeout, missing heartbeat, worker self-report or one negative read from an eventually consistent list. For eventual consistency, require a documented horizon/procedure or authenticated signed terminal attestation; otherwise stay cancelling/quarantined.

**Closure evidence:** TERM-001..003 and provider-specific P1/P2 evidence. Kubernetes is an analogous warning: deletion may remain pending while finalizers run, and forced API removal does not itself prove a process stopped on its node ([API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/), [Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)).

### LCR-005 — High: operation-level idempotency is underspecified

**Observation:** Schema requires request_id for cancel/close, while logical API signatures omitted it. Duplicate renewal IDs returned the original result without binding that ID to the request body.

**Risk:** Reusing a cancel/close/renewal ID with a different reason, duration or attempt can cause ambiguous behavior.

**Required treatment:** Scope request IDs by authenticated principal, job and operation. Bind them to canonical request digests. Same ID/same body returns original outcome; same ID/different body returns IDEMPOTENCY_CONFLICT. Align contract signatures and schema.

**Closure evidence:** API/schema cross-reference and operation-replay vectors.

### LCR-006 — High: heartbeat replay and monitor restart semantics are incomplete

**Observation:** Sequence monotonicity was specified but no monitor incarnation/epoch existed. Same sequence with changed content was not distinguished from a valid duplicate.

**Risk:** A stale monitor can replay liveness observations or a restarted monitor can reset sequence numbers and cause new heartbeats to be rejected or old ones accepted.

**Required treatment:** Authenticate monitor identity; bind messages to broker-issued monitor_epoch and attempt; same epoch/sequence/same digest is duplicate, same sequence/different digest is conflict, lower sequence or old epoch is stale. Use broker receipt time for freshness. Heartbeats never renew leases or prove termination.

**Closure evidence:** HBT-003/004 and provider monitor authentication tests.

### LCR-007 — High: state/API/schema semantics are not fully reconciled

**Observation:** retry_wait had no explicit timeout path; job_status used a coarse termination_confirmed boolean and did not report termination evidence state separately from cleanup.

**Risk:** Consumers may treat a boolean as sufficient proof, or a retry_wait job whose deadline expires may remain without a defined terminal path.

**Required treatment:** Define retry_wait → timed_out when no attempt is active and cleanup is confirmed; represent termination status/evidence and cleanup status separately; include request IDs in logical API signatures; document semantic preconditions that JSON Schema cannot express.

**Closure evidence:** Updated state transition table, job_status schema and STATE/TERM vectors.

### LCR-008 — Medium: retry-policy cross-field constraints need semantic validation

**Observation:** Local JSON Schema bounds max_attempts and backoff values but does not alone ensure max_attempts=1 implies an empty retry list or initial_backoff <= max_backoff.

**Required treatment:** Add schema conditions for max_attempts/retryable codes and semantic validation for backoff ordering and retry eligibility. CI schema validity is not execution behavior.

## Required review exit criteria

1. LCR-001..008 are closed with exact artifact/test references or explicitly remain blockers.
2. All new P0 vectors are executed by a deterministic reference model, not only parsed and counted.
3. API/schema signatures and state transitions are consistent.
4. P1/P2 failure injection covers broker partition/failover, duplicate provider create, cancellation/retry interleavings, heartbeat replay and termination uncertainty in a disposable provider.
5. Provider-specific evidence is bound to exact configuration fingerprints.
6. Independent human review is recorded before formal PEBC acceptance; this review is not a substitute.

## Current decision

**P2A-05: NOT PASSED — REMEDIATION REQUIRED.** This review found no basis to start Python Interface design or real worker dispatch. Mock-only remains the sole permitted execution mode. P2A-GATE remains BLOCKED.


## Post-review draft remediation status (after baseline fc5cd0c)

The following proposed text/schema changes are now recorded in the PEBC lifecycle contract and schema at commit bd7559081daaeb952cbc750ef01c55ad4c86c3fc and schema follow-up d5de07221c152f8ee76756e85d6ce07d449611af:

| Finding | Draft change | Remaining closure evidence |
|---|---|---|
| LCR-001 | quorum-backed broker_epoch, per-job lease_generation, provider fencing, no quorum = fail closed | P0 reference-model tests and P1/P2 provider partition/failover tests |
| LCR-002 | durable outbox, attempt_id provider idempotency key and reconciliation | provider duplicate-create and crash-window tests |
| LCR-003 | CAS on state_version/cancellation_generation; retry/cancel race outcomes | executable interleaving model and provider race tests |
| LCR-004 | attempt/resource-generation-bound termination evidence; accepted/pending/delete request is not proof | provider-specific authoritative termination evidence and eventual-consistency tests |
| LCR-005 | operation request IDs bound to principal/job/operation/body digest; API signatures updated | executable replay/conflict tests and transport identity profile |
| LCR-006 | monitor_epoch, sequence and payload-digest semantics; worker heartbeat untrusted | monitor authentication/replay tests |
| LCR-007 | termination_status, evidence references, cleanup_status and retry_wait deadline path | state-model tests and API consumer conformance |
| LCR-008 | schema conditionals enforce retry-code cardinality for max_attempts | semantic test for initial_backoff <= max_backoff and retry eligibility remains open |

**CI:** final schema/vector/Unit/JCS run [48315497387](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48315497387) passed 7/7 jobs; 51 unit tests passed on each Python version; both JSON Schema validators passed; 35 lifecycle fixtures passed structural integrity checks.

**Decision remains CONDITIONAL FAIL / REMEDIATION REQUIRED:** new requirements are currently normative draft text and fixture definitions. The deterministic P0 reference model is not implemented/executed; P1/P2 provider tests are not run; a separate human reviewer has not signed this lifecycle review. No provider qualification or dispatch approval follows from green CI.


## P2A-05B follow-up — offline reference-model evidence

The baseline review result above remains **CONDITIONAL FAIL** as a record of the reviewed baseline `fc5cd0c`. Subsequent draft remediation and an executable offline model are now committed.

CI [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) passed 8/8 jobs. The reference runner passed 54/54 vectors (P0=46, P1=1, P2=7); the unit matrix passed 111 tests on each of Python 3.11, 3.12 and 3.13.

| Finding | Offline model coverage now present | Remaining closure evidence |
|---|---|---|
| LCR-001 | Broker epoch, lease generation, quorum-loss denial and stale-command checks | Durable consensus store and real provider fencing / split-brain failure injection |
| LCR-002 | Provider create replay by attempt ID/request digest and lost-response reconciliation | Provider duplicate-create and crash-window tests |
| LCR-003 | State-version CAS race test for retry vs cancellation; cancellation-generation fencing | Distributed outbox race and provider-side cancellation/start failure injection |
| LCR-004 | Attempt/resource-generation-bound termination predicate; eventual-consistency rejection rules | Provider-specific authenticated termination proof and consistency tests |
| LCR-005 | Operation ID/body digest replay and conflict checks | Authenticated transport principal integration |
| LCR-006 | Monitor epoch, sequence and payload-digest replay checks | Provider monitor authentication / restart testing |
| LCR-007 | Explicit readiness, lease-before-launch, retry-wait deadline and transition checks | API consumer/provider conformance |
| LCR-008 | Deterministic backoff bounds and invalid ordering test | Full Job Spec cross-field semantic validator in the production ingress path |

**Disposition:** the offline model gives executable P0 evidence for the stated semantic rules, but LCR-001..008 are not formally closed. The lock is process-local, external operations are simulated, and provider evidence is represented as model input rather than verified against a trust root. A separate Independent Human Review of the revised artifacts and P1/P2 provider testing are mandatory before P2A-05 can be passed.

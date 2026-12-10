# P2A-05C — Revised Lifecycle Adversarial Re-review

- **Review date:** 2026-12-10
- **Reviewed commit:** `6b1383a600a9cda7a96762763bf0548eca6a1296`
- **Branch:** `work/autonomous-roadmap-2026-12`
- **Review type:** AI-assisted adversarial re-review; **not an independent human review, third-party audit, or approval signature**
- **Disposition:** **CONDITIONAL FAIL — remediation required before human sign-off**
- **Execution boundary:** Offline repository review only. No broker, provider, worker, container, VM, network gateway, or hostile workload was invoked.

## 1. Scope and evidence inspected

The review examined the revised versions of:

- `docs/architecture/execution-broker-contract.md`
- `schemas/pebc/v0.1.0/pebc.schema.json`
- `src/delegate/lifecycle_reference.py`
- `tests/test_lifecycle_reference.py`
- `schemas/pebc/v0.1.0/lifecycle-test-vectors.json`
- `docs/architecture/lifecycle-reference-model.md`
- `docs/architecture/lifecycle-semantics.md`
- `docs/architecture/lifecycle-independent-review.md`
- `docs/architecture/provider-conformance-suite.md`
- `docs/acceptance/pebc-v0.1.0/test-results.md`
- `docs/execution/task-ledger.md`

The reviewed source is pinned to commit [`6b1383a`](https://github.com/yahya-mehrabani/DeleGATE-GPT/commit/6b1383a600a9cda7a96762763bf0548eca6a1296).

### CI evidence

- Final workflow for the reviewed documentation commit: [run 48333589905](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48333589905) — **8/8 jobs successful**.
- Lifecycle code/model run: [run 48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) — **54/54 lifecycle vectors passed**, and **111 unit tests passed on each of Python 3.11, 3.12 and 3.13**.
- The CI evidence establishes repository-level validation only. It does not establish durable distributed transactions, provider enforcement, authenticated attestation, or actual resource termination.

## 2. Positive changes confirmed

The revised artifacts materially improve on the reviewed baseline:

1. Contract text now explicitly requires quorum-backed lease authority, broker epochs, attempt lease generations, cancellation generations, and provider-side fencing.
2. Admission/provider-operation idempotency and reconciliation after ambiguous responses are specified.
3. Retry/cancellation arbitration has a defined state-version linearization point.
4. Termination evidence is tied to a provider resource generation and rejects common non-proof signals such as an accepted delete request, a missing heartbeat, or one eventually consistent negative read.
5. The offline model executes all 54 checked-in lifecycle vectors and includes focused in-process concurrency and failure-condition tests.
6. Documentation consistently states that the model is in-memory and that P1/P2 provider testing has not occurred.

These are real improvements, but the following review findings prevent a pass.

## 3. Findings

### RVR-001 — High: terminal cancellation rejection is persisted as an accepted cancellation

**Affected code:** `LifecycleReferenceModel.request_cancel`.

The method binds/stores an operation result with state `cancelling` before checking whether the Job is already terminal. For a terminal Job, the first call then raises `TERMINAL_STATE`, but the operation record remains. Replaying the same `request_id` returns the stored `cancelling` result instead of the original rejection.

**Impact:** Repeated delivery of one idempotent request can change the observable result from rejection to apparent acceptance, even though no cancellation transition occurred.

**Required correction:**
- Validate the current state before persisting a successful operation result.
- Persist deterministic rejected outcomes only if the API contract explicitly defines replay semantics for rejected operations.
- Add a vector and unit test: cancel a terminal Job, replay the same principal/job/request ID/body, and assert that both calls have the same terminal rejection and the Job remains unchanged.

### RVR-002 — High: finalization bypasses source-state and completion invariants

**Affected code:** `LifecycleReferenceModel.finalize`.

The method checks that the requested target belongs to a small terminal-state set, but does not validate that the current source state is allowed to transition to that target. More importantly, when `active_attempt_id` is absent, it checks only `job.cleanup_status == "confirmed"`. The per-attempt checks for termination, credential revocation, `artifacts_finalized`, and `independently_verified` are skipped.

A concrete path exists in the model: `mark_retry_wait` clears `active_attempt_id`; after cleanup is marked confirmed, `finalize(..., COMPLETED)` can succeed without requiring artifact finalization or independent verification for the prior attempt.

**Impact:** The executable model can accept a completed outcome without satisfying the contract's completion predicate. The same missing source-state guard also makes terminal-state legality dependent on call ordering rather than the declared transition graph.

**Required correction:**
- Make finalization target-specific and source-state-aware (for example, `COMPLETED` only from `collecting`, and `CANCELLED` only from `cancelling` after its gates).
- Evaluate completion requirements against the exact attempt being finalized, not only `active_attempt_id`.
- Add negative tests for completion from `retry_wait`, `cancelling`, and a no-active-attempt state without verified artifacts.

### RVR-003 — High: provider create/start paths do not consistently enforce the fencing tuple

**Affected code:** `LifecycleReferenceModel.provider_create`, `mark_running`, and `provider_mutation`.

The contract requires every provider-side mutation, including create/start, to carry and enforce the authenticated fencing tuple. The model has a separate `provider_mutation` method that checks broker epoch, attempt lease generation, operation identity and cancellation generation. However, `provider_create` is a separate side-effect path: it accepts no broker epoch, lease generation, or operation ID and checks only quorum and cancellation generation. `mark_running` also performs the modeled start transition without routing through the provider-mutation fencing check. In addition, the modeled provider high-water record tracks broker epoch but not an independently persisted per-job lease-generation high-water mark.

**Impact:** The model's provider-create/start path does not exercise the same fencing invariant as the contract. The current successful vectors therefore do not demonstrate that stale create/start commands are rejected across leadership change or lease-generation rotation.

**Required correction:**
- Route every modeled provider mutation through one fenced operation primitive, or make each operation validate the complete tuple.
- Model provider-side persistence of both epoch and relevant lease-generation high-water marks.
- Require reconciliation/fencing after epoch advance before a non-terminal attempt can resume.
- Add stale-epoch and stale-generation vectors for create, start, cancel, renew, collect, and cleanup paths.

### RVR-004 — High: termination evidence does not bind to the exact requested operation

**Affected code:** `TerminationEvidence`, `request_termination`, and `confirm_termination`.

The contract requires termination evidence to be bound to the exact `termination_operation_id`. The model does not persist an expected termination operation ID on the attempt. Its confirmation predicate checks only that `evidence.operation_id` is non-empty; it does not compare the supplied value with the operation that was actually requested.

The model also checks that source identity and configuration fingerprint are non-empty, not that they match an authorized provider evidence profile. The documentation correctly acknowledges that authenticity is not established by this model; exact operation correlation is still a model-level semantic requirement.

**Impact:** Evidence for another operation could satisfy the model's operation-ID predicate for the same resource generation.

**Required correction:**
- Persist the termination operation ID when termination is requested.
- Require exact operation-ID equality during confirmation.
- Add negative vectors for wrong operation ID, wrong provider/source identity, and wrong configuration fingerprint.
- Keep cryptographic authenticity and trust-root validation explicitly assigned to provider-specific qualification.

### RVR-005 — Medium: heartbeat monitor identity is not bound to the attempt's provider identity

**Affected code:** `register_monitor` and `heartbeat`.

`register_monitor` accepts a provider ID for any existing attempt without checking that it matches `attempt.provider_id`. `heartbeat` checks the registered (provider ID, attempt ID, monitor epoch) tuple, but does not independently bind that provider ID to the attempt's recorded provider.

**Impact:** At the reference-model level, an unrelated provider identifier can be registered for an attempt and then produce accepted heartbeat observations. Real transport authentication is rightly outside this model, but the provider/attempt identity relation can and should be tested here.

**Required correction:**
- Require the monitor's provider identity to equal the provider bound to the attempt.
- Model authorized monitor-epoch issuance/rotation as a broker-controlled action.
- Add a cross-provider heartbeat rejection vector. Provider credential authentication remains a P1/P2 integration obligation.

### RVR-006 — Medium: renewal idempotency namespace differs from the contract

**Affected code:** `LifecycleReferenceModel.renew_lease`.

The contract defines the renewal key as (authenticated principal, job, attempt, renewal ID). The model indexes renewal operations by (principal, job, operation, renewal ID), omitting `attempt_id` from the key and relying on the caller-supplied body digest to distinguish attempts.

**Impact:** The model is not a direct executable representation of the stated uniqueness namespace. Correctness currently depends on every caller constructing and supplying a canonical digest that includes all relevant fields.

**Required correction:**
- Include `attempt_id` in the operation key, or explicitly revise the contract to make canonical-body-digest binding the sole discriminator.
- Add a same-renewal-ID/different-attempt test, including replay after a prior attempt has become stale.

### RVR-007 — Medium: Schema and API surface still have lifecycle gaps

**Affected artifacts:** `execution-broker-contract.md` and `pebc.schema.json`.

Two cross-artifact gaps remain:

1. The logical API defines `collect_artifacts(job_id, request_id)`, but the schema root union defines an `artifact_manifest` response and does not define a corresponding `collect_artifacts_request` message carrying `request_id`.
2. The network schema permits `protocol: "udp"` with `application_protocol: "http"` or `"https"`. The contract says HTTP/HTTPS are TCP-only and UDP is rejected by the v0.1.0 baseline unless a separately reviewed protocol profile and enforcing gateway capability are approved. No such profile selector is represented in the current schema.

**Impact:** A schema-valid message can still conflict with normative baseline admission semantics; the artifact collection request cannot be structurally validated through the declared message union.

**Required correction:**
- Add the missing artifact-collection request shape and include it in the root message union, or explicitly document why it is transport-only and define its validation contract elsewhere.
- Encode the baseline UDP restriction in schema where practical and retain a semantic admission check for any reviewed extension profile.
- Add negative vectors for UDP+HTTP(S) and positive/negative vectors for artifact collection request IDs.

## 4. Documentation consistency notes

- PEBC §6.3 specifies quorum/epoch/lease fencing and heartbeat behavior, while §13 still lists “lease and heartbeat semantics under network partitions” as an open decision. Clarify that the normative safety invariant is decided but the concrete quorum-store/provider profile remains open.
- `problem.code` does not enumerate several lifecycle errors emitted by the reference model (for example `NO_QUORUM`, `STALE_EPOCH`, `STALE_STATE_VERSION`, `LEASE_EXPIRED`, and `HEARTBEAT_CONFLICT`). Decide which are internal-only and map them to public contract errors, or add the appropriate stable wire codes.
- The baseline review record remains historically valid for commit `fc5cd0c`; it should not be overwritten. This document is the subsequent review record and must retain its own disposition.

## 5. Disposition and gate

**This re-review is CONDITIONAL FAIL / REMEDIATION REQUIRED.** The offline reference-model result remains valid within its stated scope, but it does not close LCR-001..008 and the additional RVR findings above expose model and cross-artifact gaps that should be resolved before a human reviewer is asked to approve the revised lifecycle package.

| Gate | Current disposition |
|---|---|
| P2A-05B offline reference model | PASS — offline model scope only |
| P2A-05 revised lifecycle semantics | IN_PROGRESS |
| LCR-001..008 formal closure | NOT CLOSED |
| RVR-001..007 remediation | REQUIRED |
| Independent human review/signature | NOT PERFORMED — required |
| P1/P2 provider failure-injection | NOT RUN |
| P2A-GATE | BLOCKED |
| Python Interface | NOT STARTED |
| Real worker dispatch | DENIED; mock-only remains the sole permitted execution mode |

## 6. Human reviewer checklist

A separate human reviewer should, at minimum:

1. Review the exact commit and independently reproduce or challenge RVR-001..007.
2. Verify each remediation against the contract, schema, model, tests, and executable vectors—not just prose changes.
3. Confirm that LCR-001..008 have explicit closure evidence or remain listed as blockers.
4. Review the contract/schema transport and semantic-validation boundary, including the network-profile exception.
5. Sign a digest-pinned decision identifying the reviewer, date, scope, reviewed commit, residual risks, and explicit pass/conditional-fail outcome.
6. Keep P1/P2 provider tests separate from this document review; they require a selected broker/provider, dedicated disposable non-production environment, synthetic data/credentials, cost limits, cleanup/revocation evidence, and explicit authorization.

**No human approval is implied by this report or by green CI.**


---

## 7. Remediation verification — 2026-12-10

This follow-up preserves the original **CONDITIONAL FAIL** as the result for the originally reviewed commit. The seven RVR findings have since been remediated at the offline model / schema / contract level:

| Finding | Current correction | Regression evidence |
|---|---|---|
| RVR-001 | Terminal state is checked before a successful cancellation result is persisted; rejected replay remains rejected | `test_terminal_cancel_rejection_is_stable_across_replay` |
| RVR-002 | Target-specific source-state guards and per-attempt finalization gates; completed requires artifacts and independent verification | `test_finalize_requires_legal_source_and_completed_verification_gates` |
| RVR-003 | Create and start use fenced provider-mutation validation; epoch and provider/job lease-generation high-water marks are checked | `test_provider_create_and_start_enforce_epoch_and_lease_fencing` |
| RVR-004 | Termination evidence matches the exact pending operation ID, provider source identity and configuration fingerprint | `test_termination_evidence_must_match_operation_source_and_configuration` |
| RVR-005 | Monitor identity is provider/attempt-bound; monitor epoch issuance is an explicit quorum-backed broker action | `test_monitor_registration_and_heartbeat_are_bound_to_attempt_provider` |
| RVR-006 | Renewal idempotency key includes authenticated principal, job, attempt and renewal ID | `test_lease_renewal_idempotency_scope_includes_attempt_id` |
| RVR-007 | Schema exposes `collect_artifacts_request`; v0.1.0-draft baseline is TCP-only; public lifecycle error vocabulary is aligned | `COLLECT-VALID-001`, `COLLECT-INVALID-001`, `NETWORK-INVALID-UDP-001`, `PROBLEM-VALID-LIFECYCLE-001` |

### Verified CI

- Reviewed source commit: [`13dbf217260beee407c280f73cdfb66860f5abac`](https://github.com/yahya-mehrabani/DeleGATE-GPT/commit/13dbf217260beee407c280f73cdfb66860f5abac)
- CI run: [48475265656](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48475265656)
- Eight of eight workflow jobs: PASS.
- Lifecycle reference model: 54/54 vectors PASS (P0=46, P1=1, P2=7).
- Unit tests: 117 passed on each of Python 3.11, 3.12 and 3.13.
- Python jsonschema and Ajv 2020-12: PASS.
- RFC 8785 Python/Node canonical-byte and SHA-256 parity: PASS.

### Re-review disposition

**AI-assisted remediation re-review: PASS, limited to the inspected model/schema/contract and automated evidence.** The findings' stated correction criteria are covered by implementation and regression tests in the offline reference-model scope.

**Independent Human Review: PENDING.** This report is not a human audit or approval signature. A separate reviewer must inspect the exact digest-pinned package and record their own outcome. P1/P2 provider conformance remains NOT RUN; P2A-05 and P2A-GATE remain open/blocked. No Python interface or real worker dispatch is authorized.

# P2A-05B — Executable Lifecycle Reference Model

- Contract baseline: PEBC 0.1.0-draft
- Implementation: `src/delegate/lifecycle_reference.py`
- Runner: `scripts/run-lifecycle-reference-model.py`
- Tests: `tests/test_lifecycle_reference.py`
- Fixtures: `schemas/pebc/v0.1.0/lifecycle-test-vectors.json`
- Status: **PASS — offline deterministic reference-model scope only**
- Provider/runtime qualification: **NOT RUN**

## Purpose and trust boundary

The reference model is an executable specification for lifecycle semantics. It is independent of the DeleGATE orchestration workflow, process supervisor, provider SDKs, Docker, VMs, network services and external databases. It uses only Python standard-library facilities.

It tests idempotent admission, attempt identity, provider create replay, retry eligibility/backoff, lease expiry/renewal, broker epoch/quorum fencing, monitor epochs, cancellation arbitration, state transitions, termination evidence, cleanup and reconciliation.

It is not an Execution Broker, scheduler, provider adapter, durable transactional store, consensus implementation or security boundary. It does not verify signatures, call provider APIs, start or stop processes, or prove that real resources terminate.

## Model structure

| Element | Responsibility |
|---|---|
| `LifecycleReferenceModel` | Owns jobs, idempotency bindings, operation replay records, provider operation records and monitor epochs |
| `JobRecord` | Job identity, immutable spec digest, state/version, cancellation generation, broker epoch, attempt history and outbox flags |
| `AttemptRecord` | Attempt ID/number, provider resource ID/generation, lease verifier/generation, heartbeat cursor, termination evidence, revocation and cleanup state |
| `TerminationEvidence` | Exact job/attempt/provider/resource-generation/operation binding plus assurance, source, configuration fingerprint, process-tree and resource stop/fencing predicates |
| `LifecycleError` | Stable semantic rejection code |

The model serializes state mutations with a process-local re-entrant lock. This gives deterministic in-process linearization points for model tests only. It is not a substitute for a durable transaction, database uniqueness constraint, consensus protocol or provider-side fencing.

## Executed semantic rules

### Admission and idempotency

- Submission binds (authenticated principal, idempotency key) to (job ID, spec digest).
- Same pair and same request replays the original Job; changed Job ID or digest conflicts.
- Concurrent duplicate submissions produce one binding and no Attempt reservation at submit time.
- Operation records are scoped by principal, Job, operation and request ID, then bound to a request-body digest. Changed-body reuse conflicts.

### Attempt and provider operation identity

- Each reservation produces a broker-generated Attempt ID and monotonically increasing number.
- A prior Attempt blocks replacement until termination, credential revocation and cleanup are confirmed.
- Provider create is keyed by Attempt ID and request digest. Same-digest replay returns the original resource; changed digest conflicts.
- Reconciliation uses the original Attempt ID. Unknown provider state is quarantined rather than replaced with a new Attempt.
- Provider qualification in the model requires create idempotency and lookup by Attempt ID.

### Retry and state transitions

- Retry eligibility checks explicit failure allowlist, attempt budget, deadline, cancellation state, termination status, credential revocation and cleanup.
- Backoff uses integer arithmetic and deterministic ceiling/capping; invalid initial/max ordering is rejected.
- State transitions check expected state version and active Attempt identity.
- A callback from an old Attempt is rejected; terminal states are immutable.
- Deadline expiry during retry_wait suppresses the retry outbox and only becomes timed_out after cleanup is confirmed.

### Readiness, lease and broker fencing

- A Job cannot enter ready unless the active Attempt has a provider resource and mandatory pre-start gates pass.
- A lease can only be issued to an active ready Attempt.
- Launch requires ready state, passed pre-start gates, a non-empty lease verifier and a lease that has not expired at the supplied logical tick.
- Exact expiry is denied; there is no grace interval.
- Broker epoch, lease generation and cancellation generation are checked on provider mutations. Loss of quorum blocks admission, attempt reservation, readiness, lease operations, provider create and launch.
- The model uses an injected integer logical tick; it never consults wall-clock time.

### Heartbeat, cancellation and termination

- Heartbeats are associated with a registered provider-monitor identity and monitor epoch.
- Same sequence/same payload digest is duplicate-idempotent; same sequence/different digest conflicts; a stale monitor epoch is rejected.
- Heartbeats do not renew leases or prove termination.
- Retry and cancellation contend on a state-version compare-and-swap. Cancellation fences unsent outbox work with a higher cancellation generation; a start command using an old generation is rejected.
- Termination requires exact Attempt/resource-generation binding, Verified assurance, source identity, a configuration fingerprint, a non-executable process tree and a stopped or restart-fenced resource.
- One eventually consistent negative read is insufficient. Eventual consistency requires the horizon or a signed terminal attestation.
- Cleanup failure moves the Job to cleanup_failed and quarantine. A cancellation acknowledgement is not terminal cancellation.

## Vector and CI result

The checked-in vector file contains **54 vectors**: 46 tagged P0, one P1 and seven P2. All 54 execute offline through the runner. P1/P2 labels retain provider-conformance tier meaning; offline simulation is not provider testing.

Final CI: [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) — **8/8 jobs PASS**:
- Reference-model runner: 54/54 vectors PASS.
- Unit tests: 111 passed on Python 3.11, 111 on Python 3.12, 111 on Python 3.13.
- Python jsonschema: PASS.
- Ajv 2020-12: PASS.
- JCS byte/digest interoperability: PASS.
- Lifecycle vector integrity: PASS.

Run from repository root:

```bash
python scripts/validate-lifecycle-vectors.py
python scripts/run-lifecycle-reference-model.py
pytest
```

## Remaining proof obligations

1. Independent human re-review of revised lifecycle semantics, model and test assertions.
2. Real database transactions, unique constraints, durable transactional outbox and crash recovery.
3. Broker partition/failover and fencing under a selected deployment topology.
4. Provider-side create idempotency and authoritative lookup by Attempt ID.
5. Provider-specific termination attestations and consistency guarantees.
6. Authentication/authorization of the transport principal and provider monitor.
7. P1/P2 failure injection against a dedicated, disposable provider configuration.
8. Named risk owners, due dates, topology review and package-level digest-pinned approvals.

**Decision:** P2A-05B passes at the offline reference-model level. P2A-05 remains IN_PROGRESS pending independent human re-review and P1/P2 provider evidence. P2A-GATE remains BLOCKED; Python Interface remains NOT STARTED; real dispatch remains DENIED; mock-only remains the sole permitted execution mode.


## Re-review regression coverage (2026-12-10)

Six additional unit-test groups plus quorum-gated monitor-epoch issuance checks cover RVR-001..RVR-006: stable terminal-cancel rejection replay, source-state/finalization gates, stale provider epoch and lease-generation rejection on create/start, exact termination operation/source/configuration binding, monitor-provider identity, and attempt-scoped lease-renewal idempotency. Schema vectors add valid/invalid artifact-collection request cases and a TCP-only UDP rejection case.

Latest code CI at the time of this update: [run 48475265656](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48474930088), all eight jobs successful; 54/54 lifecycle vectors; 117 unit tests for each supported Python version; Python jsonschema and Ajv 2020-12 both successful.

The model remains in-memory and does not qualify a distributed broker, provider, authenticated evidence source or runtime.

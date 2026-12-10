# Test Results — PEBC v0.1.0

- **Status:** PARTIAL — strict parser and JCS interoperability suites PASS; prototype limits remain provisional; overall package incomplete
- **Last updated:** 2026-12-09

## Result semantics

Use only: NOT RUN, PASS, FAIL, BLOCKED, WAIVED (with approved waiver), NOT APPLICABLE (with rationale). Attach immutable CI run URLs and exact artifact digests.

## Existing structural validation baseline

| Check | Implementation | Result | Evidence | Limitation |
|---|---|---|---|---|
| Draft 2020-12 shared schema vectors | Python jsonschema / Draft202012Validator + FormatChecker | PASS 10/10 | CI run [48267289803](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48267289803), commit `19992c7cd534d9b64484b34e9babc16b22970147` | Structural/schema and configured format checks only |
| Draft 2020-12 shared schema vectors | Node Ajv 8 / Ajv 2020-12 + ajv-formats | PASS 10/10 | Same CI run and commit | Structural/schema and configured format checks only |

These results do not prove duplicate-key rejection, strict UTF-8 handling, NaN/Infinity rejection, depth/payload limits, JCS correctness, semantic expiry, DNS enforcement, filesystem safety, evidence authenticity or isolation.

## P2A-02 strict parser implementation — PASS

CI: [run 48272627283](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48272627283), commit `19826852c0380bdba7beaf16c9764ce22e08d587`. All jobs passed: unit matrix Python 3.11/3.12/3.13 and both schema validator jobs. The Python 3.13 unit log reports 49 passed.

Implementation: `src/delegate/strict_json.py`; tests: `tests/test_strict_json.py`.

The parser accepts raw bytes only; applies the payload-byte ceiling before decoding; decodes UTF-8 strictly; checks container nesting before invoking the JSON decoder; rejects duplicate decoded object names; rejects NaN/Infinity and numeric overflow to non-finite float; rejects unpaired Unicode surrogate escapes while accepting valid surrogate pairs; and applies object-member, array-item, string-character and numeric-token ceilings. Errors use stable codes and do not include submitted payload content.

**Important limitation:** the default limits below are conservative prototype defaults, not accepted normative PEBC limits. They require review against the contract's maximum job size, provider limits and deployment resource budgets before formal acceptance. CI success proves the current implementation's unit behavior, not that these values are suitable for every deployment.

| Limit | Prototype default | Unit boundary coverage |
|---|---:|---|
| Raw payload | 1,048,576 bytes (1 MiB) | Exact limit accepted; +1 byte rejected |
| Container nesting | 64 | Exact depth accepted; +1 rejected |
| Decoded string/key | 262,144 Unicode code points | Over-limit rejection |
| Object members | 4,096 per object | Over-limit rejection |
| Array items | 4,096 per array | Over-limit rejection |
| Numeric token | 128 source characters | Over-limit rejection |

### Parser test matrix

| Test ID | Input / condition | Expected outcome | Result | Evidence |
|---|---|---|---|---|
| PARSE-001 | Duplicate key at root | Reject | PASS — CI 48272627283 | `test_duplicate_key_at_root_is_rejected` |
| PARSE-002 | Duplicate key nested | Reject | PASS — CI 48272627283 | `test_duplicate_key_in_nested_object_is_rejected` |
| PARSE-003 | Malformed/truncated UTF-8 | Reject before JSON parse | PASS — CI 48272627283 | parametrized malformed UTF-8 vectors |
| PARSE-004 | Invalid continuation/overlong/surrogate UTF-8 | Reject before JSON parse | PASS — CI 48272627283 | parametrized malformed UTF-8 vectors |
| PARSE-005 | NaN, Infinity, -Infinity and overflow to infinity | Reject | PASS — CI 48272627283 | constant and overflow tests |
| PARSE-006 | Payload exactly at byte limit | Accept if otherwise valid | PASS — CI 48272627283 | exact-boundary test |
| PARSE-007 | Payload one byte over limit | Reject before parse | PASS — CI 48272627283 | over-limit test |
| PARSE-008 | Nesting at configured maximum | Accept | PASS — CI 48272627283 | exact-depth test |
| PARSE-009 | Nesting one level over maximum | Reject before parse | PASS — CI 48272627283 | over-depth test |
| PARSE-010 | String/member/array/numeric-token limits | Reject over-limit input | PASS — CI 48272627283 | individual boundary tests |
| PARSE-011 | Error does not reflect submitted payload | Bounded diagnostic | PASS — CI 48272627283 | malformed payload redaction test |

Additional coverage: duplicate names that become equal after JSON escape decoding, delimiters inside strings, escaped quotes/backslashes, unpaired-surrogate rejection, valid surrogate-pair acceptance, bytes-only API and invalid limit configuration. All five jobs in CI run 48272627283 completed successfully.

## Semantic and conformance tests

| Area | IDs | Result | Evidence / notes |
|---|---|---|---|
| Schema structural validation | SCH-004 | PASS (10/10 shared vectors) | Dual-validator CI above |
| Strict ingress parser | PARSE-001..011 | PASS | 49 total unit tests passed on Python 3.11, 3.12 and 3.13 in [CI run 48272627283](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48272627283); parser limits remain provisional |
| JCS canonicalization/digest | DIG-001..002 | PASS — 9/9 vectors | Python rfc8785 0.1.4 and Node canonicalize 2.1.0; exact canonical-byte and SHA-256 parity; CI run 48277936065 |
| Network policy and redirects | NET-001..002 | NOT RUN | Offline specification review pending; provider enforcement not tested |
| Idempotency/replay/concurrency | IDE-001..003, REC-001 | NOT RUN | Lifecycle semantic reconciliation pending |
| Lease/attempt/state/termination | LEA-001, STA-001..002, CAN-001..002 | NOT RUN | Contract/conformance review pending |
| Isolation/control-plane separation | ISO-001..004 | NOT RUN | P3 only; no target or authorization |

## Run record template

For every execution append:
- Test suite/version and test IDs:
- Source commit and exact artifact digests:
- Tool/runtime/library versions:
- Environment and platform:
- CI run URL and job:
- Started/finished UTC timestamps:
- Expected and actual results:
- Pass/fail counts:
- Logs/artifact references:
- Reviewer:
- Deviations and limitations:

## Prohibited inference

A green schema job is not parser-hardening evidence, a conformance pass is not isolation evidence, and no offline test is a substitute for separately authorized provider security qualification.


## P2A-03 RFC 8785 JCS interoperability — PASS

CI: https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065
Source commit: 11a7e8e6c2a70b9f6baf6fc610475d4cfab9db63

- Python 3.12.16 / rfc8785 0.1.4 (Trail of Bits).
- Node.js 22.23.5 / canonicalize 2.1.0.
- Nine vectors: three based on RFC 8785 Sections 3.2.2/3.2.3 and Appendix B; six PEBC-specific vectors.
- 9/9 golden canonical UTF-8 outputs matched.
- 9/9 Python and Node canonical byte sequences matched exactly.
- 9/9 independently computed SHA-256 digests matched.
- Full workflow: six jobs passed; 51 unit tests passed on each of Python 3.11, 3.12 and 3.13; both JSON Schema validators passed.
- Evidence artifact: https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065/artifacts/16270985824
- Artifact ZIP SHA-256: ae732b3d2e6c0ce44f76f219ec4b51acdbe5fc0857c29ab4ecd96dde827c7a69

Per-vector digests, byte lengths and full canonical UTF-8 hex/Base64 are recorded in jcs-interoperability-report.md and the CI artifact. The two order-permutation vectors intentionally yield the same canonical bytes and digest.

**Scope limitation:** this validates canonicalization and digest interoperability only. The Job Specification digest envelope, schema/version domain binding, mutable metadata exclusion and lifecycle point of digest creation remain OPEN decisions. The strict parser remains the ingress gate; the JCS libraries are not relied upon to reject duplicate names or malformed input.


## P2A-04 Network Security Decision — DESIGN COMPLETE / TESTS NOT RUN

- Proposed ADR: docs/decisions/ADR-0004-egress-security-enforcement.md
- Decision record: network-security-decision.md
- Conformance coverage: NET-001..NET-016 added to provider-conformance-suite.md.
- Proposed baseline: external network default-deny plus separately administered application-aware Egress Gateway; gateway-owned DNS; full A/AAAA/CNAME validation; connection-time pinning; IANA registry-based address classification; per-hop redirect checks; explicit CONNECT restrictions; UDP/QUIC denial; fail-closed behavior.
- Proposed deterministic P0 fixtures: 26 cases in schemas/pebc/v0.1.0/network-test-vectors.json.
- **Test status:** NET-001..NET-016 and all 26 fixtures are specifications only. No gateway, firewall, provider, resolver, redirect, CONNECT, metadata or bypass test has been executed.
- **P3 restriction:** NET-013 gateway-bypass testing requires separate written authorization and a disposable target.
- **Residual limitation:** pass-through HTTPS CONNECT cannot inspect encrypted inner HTTP Host/path without TLS termination.
- **Acceptance:** independent security review and formal ADR/PEBC approval remain pending; P2A-GATE remains BLOCKED.



## P2A-05B executable lifecycle reference model — PASS (offline semantic scope)

- Model: `src/delegate/lifecycle_reference.py`
- Fixture runner: `scripts/run-lifecycle-reference-model.py`
- Unit tests: `tests/test_lifecycle_reference.py`
- Vectors: `schemas/pebc/v0.1.0/lifecycle-test-vectors.json`
- Source commit: `ba4eb912d8ce4d942cd881c53344362aab77a336`
- CI: [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998)
- Workflow: **8/8 jobs PASS**.
- Reference-model runner: **54/54 vectors PASS** (P0=46, P1=1, P2=7; P1/P2 labels do not imply provider testing).
- Unit test matrix: **111 passed** on Python 3.11, **111 passed** on Python 3.12 and **111 passed** on Python 3.13.
- Schema validators: Python jsonschema PASS; Ajv 2020-12 PASS.
- JCS canonical-byte and SHA-256 parity: PASS.
- Lifecycle fixture integrity: 54 unique vectors with valid profile values.

### Coverage

Principal-scoped idempotency, operation-body replay conflicts, concurrent duplicate admission, attempt identity, provider-create replay, retry allowlists/backoff, quorum/epoch/lease/cancellation fencing, readiness gates, lease-before-launch, heartbeat monitor epochs/replay, retry/cancellation CAS arbitration, termination evidence, cleanup/quarantine and reconciliation after response loss.

### Explicit limitations

The reference model is pure Python and in-memory. Its lock serializes operations only inside one process; it does not prove durable database linearizability, a production transactional outbox, broker split-brain prevention, provider-side fencing, external provider idempotency, attestation authenticity or actual process/resource termination. No provider API, network endpoint, broker service, worker, container or VM was called or started. P1/P2 provider failure-injection remains **NOT RUN**.

**Gate effect:** P2A-05B passes at the offline reference-model level. P2A-05 remains IN_PROGRESS pending independent human re-review and provider-specific P1/P2 tests. P2A-GATE remains BLOCKED.


## P2A-05C lifecycle re-review remediation — SOFTWARE/SCHEMA CI PASS

- Reviewed code baseline before docs-only handoff: `13dbf217260beee407c280f73cdfb66860f5abac`.
- CI: [run 48475265656](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48474930088) — **8/8 jobs PASS**.
- Lifecycle reference model: **54/54 vectors PASS** (P0=46, P1=1, P2=7; P1/P2 labels do not imply provider testing).
- Unit tests: **117 passed** on Python 3.11, **117 passed** on Python 3.12, **117 passed** on Python 3.13.
- Schema: Python jsonschema PASS; Ajv 2020-12 PASS. The schema vector set now includes explicit collection-request and TCP-only/UDP-negative cases.
- JCS Python/Node canonical-byte and SHA-256 parity: PASS.
- Lifecycle fixture integrity: PASS.

### RVR remediation map

| Finding | Implemented correction | Regression evidence |
|---|---|---|
| RVR-001 | Check terminal state before persisting a successful cancellation idempotency result | `test_terminal_cancel_rejection_is_stable_across_replay` |
| RVR-002 | Restrict finalization by source state and exact attempt gates; completed requires artifacts and independent verification | `test_finalize_requires_legal_source_and_completed_verification_gates` |
| RVR-003 | Provider create/start use fenced provider-mutation path; high-water epoch and lease-generation checks | `test_provider_create_and_start_enforce_epoch_and_lease_fencing` |
| RVR-004 | Termination operation ID, source identity and configuration fingerprint must match attempt-bound expectations | `test_termination_evidence_must_match_operation_source_and_configuration` |
| RVR-005 | Monitor registration and heartbeat must match attempt provider identity | `test_monitor_registration_and_heartbeat_are_bound_to_attempt_provider` |
| RVR-006 | Renewal idempotency key includes attempt ID | `test_lease_renewal_idempotency_scope_includes_attempt_id` |
| RVR-007 | Added collect_artifacts_request and TCP-only v0.1.0-draft schema rule | `COLLECT-VALID-001`, `COLLECT-INVALID-001`, `NETWORK-INVALID-UDP-001` schema vectors |

**Limit:** this is AI-assisted code/schema review plus automated CI, not a separate human review. No broker/provider endpoint, container, VM, worker, network gateway or actual termination was exercised. P1/P2 provider conformance remains NOT RUN. P2A-05 remains IN_PROGRESS pending digest-pinned independent human review and provider testing.

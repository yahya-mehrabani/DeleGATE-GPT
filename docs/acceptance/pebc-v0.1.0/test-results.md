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


## P2A-05 lifecycle fixture validation

- Lifecycle semantic baseline: docs/architecture/lifecycle-semantics.md.
- Contract and schema changes: retry_policy is part of immutable Job Spec; lease renewal is attempt-bound and duration-based; heartbeat is a distinct provider-monitor message; status includes attempt/lease/heartbeat metadata and retry_wait/cancelling states.
- Lifecycle expected-outcome fixtures: 21 vectors covering idempotency, attempt identity, retry, lease, heartbeat, cancellation, state transitions, cleanup and reconciliation.
- CI run: [48288961455](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48288961455) — lifecycle fixture integrity passed; Python unit tests, Python JSON Schema, Ajv 2020-12 and JCS parity also passed.
- Important limitation: fixture-integrity CI checks structure and unique IDs only. It does not execute lifecycle semantics, a broker, provider, worker, cancellation, termination or cleanup. P1/P2 conformance remains NOT RUN.


## P2A-05 independent lifecycle review status

The independent lifecycle review of baseline fc5cd0c is recorded in docs/architecture/lifecycle-independent-review.md. It found CONDITIONAL FAIL / REMEDIATION REQUIRED (3 Critical, 4 High, 1 Medium findings). The draft contract and schema now include proposed fencing, provider-side idempotency, cancellation arbitration and termination evidence semantics. The additional LCR vectors are expected outcomes only. This file records CI and design evidence, not provider security qualification.


## P2A-05 lifecycle review and schema CI — PASS (structural validation only)

- Source commit: d5de07221c152f8ee76756e85d6ce07d449611af
- CI run: [48315497387](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48315497387)
- Workflow conclusion: SUCCESS — 7/7 jobs.
- Python unit matrix: 51 passed on Python 3.11, 51 passed on Python 3.12, 51 passed on Python 3.13.
- JSON Schema: Python jsonschema PASS; Ajv 2020-12 PASS.
- JCS Python/Node canonical byte and SHA-256 parity: PASS.
- Lifecycle fixture integrity: PASS — 35 vectors, unique IDs and allowed profile values.
- The CI run validates the revised schema and fixture structure. It does NOT run the lifecycle reference model (not yet implemented), a broker, a provider, lease partition/failover, retry/cancellation race, heartbeat authentication, termination proof or cleanup. P1/P2 provider conformance remains NOT RUN.

The first review commit exposed Ajv strict-mode typing errors in the new retry-policy conditionals. Explicit array/numeric types were added in follow-up schema commits; the final run above passed both independent validators. This records the corrected final outcome rather than hiding the intermediate failures.

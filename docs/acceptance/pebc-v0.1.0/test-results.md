# Test Results — PEBC v0.1.0

- **Status:** PARTIAL — strict parser implementation and unit tests added; CI execution pending
- **Last updated:** 2026-12-09

## Result semantics

Use only: NOT RUN, PASS, FAIL, BLOCKED, WAIVED (with approved waiver), NOT APPLICABLE (with rationale). Attach immutable CI run URLs and exact artifact digests.

## Existing structural validation baseline

| Check | Implementation | Result | Evidence | Limitation |
|---|---|---|---|---|
| Draft 2020-12 shared schema vectors | Python jsonschema / Draft202012Validator + FormatChecker | PASS 10/10 | CI run [48267289803](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48267289803), commit `19992c7cd534d9b64484b34e9babc16b22970147` | Structural/schema and configured format checks only |
| Draft 2020-12 shared schema vectors | Node Ajv 8 / Ajv 2020-12 + ajv-formats | PASS 10/10 | Same CI run and commit | Structural/schema and configured format checks only |

These results do not prove duplicate-key rejection, strict UTF-8 handling, NaN/Infinity rejection, depth/payload limits, JCS correctness, semantic expiry, DNS enforcement, filesystem safety, evidence authenticity or isolation.

## P2A-02 strict parser implementation

Implementation: `src/delegate/strict_json.py`; tests: `tests/test_strict_json.py`.

The parser accepts raw bytes only; applies the payload-byte ceiling before decoding; decodes UTF-8 strictly; checks container nesting before invoking the JSON decoder; rejects duplicate decoded object names; rejects NaN/Infinity and numeric overflow to non-finite float; and applies object-member, array-item, string-character and numeric-token ceilings. Errors use stable codes and do not include submitted payload content.

**Important limitation:** the default limits below are conservative prototype defaults, not accepted normative PEBC limits. They require review against the contract's maximum job size, provider limits and deployment resource budgets before production use.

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
| PARSE-001 | Duplicate key at root | Reject | IMPLEMENTED — CI pending | `test_duplicate_key_at_root_is_rejected` |
| PARSE-002 | Duplicate key nested | Reject | IMPLEMENTED — CI pending | `test_duplicate_key_in_nested_object_is_rejected` |
| PARSE-003 | Malformed/truncated UTF-8 | Reject before JSON parse | IMPLEMENTED — CI pending | parametrized malformed UTF-8 vectors |
| PARSE-004 | Invalid continuation/overlong/surrogate UTF-8 | Reject before JSON parse | IMPLEMENTED — CI pending | parametrized malformed UTF-8 vectors |
| PARSE-005 | NaN, Infinity, -Infinity and overflow to infinity | Reject | IMPLEMENTED — CI pending | constant and overflow tests |
| PARSE-006 | Payload exactly at byte limit | Accept if otherwise valid | IMPLEMENTED — CI pending | exact-boundary test |
| PARSE-007 | Payload one byte over limit | Reject before parse | IMPLEMENTED — CI pending | over-limit test |
| PARSE-008 | Nesting at configured maximum | Accept | IMPLEMENTED — CI pending | exact-depth test |
| PARSE-009 | Nesting one level over maximum | Reject before parse | IMPLEMENTED — CI pending | over-depth test |
| PARSE-010 | String/member/array/numeric-token limits | Reject over-limit input | IMPLEMENTED — CI pending | individual boundary tests |
| PARSE-011 | Error does not reflect submitted payload | Bounded diagnostic | IMPLEMENTED — CI pending | malformed payload redaction test |

Additional coverage: duplicate names that become equal after JSON escape decoding, delimiters inside strings, bytes-only API and invalid limit configuration.

## Semantic and conformance tests

| Area | IDs | Result | Evidence / notes |
|---|---|---|---|
| Schema structural validation | SCH-004 | PASS (10/10 shared vectors) | Dual-validator CI above |
| Strict ingress parser | PARSE-001..011 | IMPLEMENTED — CI PENDING | Unit suite added; do not treat as PASS until CI run succeeds |
| JCS canonicalization/digest | DIG-001..002 | NOT RUN | See JCS report |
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

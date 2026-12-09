# Test Results — PEBC v0.1.0

- **Status:** PARTIAL — structural schema baseline only
- **Last updated:** 2026-12-09

## Result semantics

Use only: NOT RUN, PASS, FAIL, BLOCKED, WAIVED (with approved waiver), NOT APPLICABLE (with rationale). Attach immutable CI run URLs and exact commit/artifact digests.

## Existing structural validation baseline

| Check | Implementation | Result | Evidence | Limitation |
|---|---|---|---|---|
| Draft 2020-12 shared schema vectors | Python jsonschema / Draft202012Validator + FormatChecker | PASS 10/10 | CI run [48267289803](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48267289803), commit `19992c7cd534d9b64484b34e9babc16b22970147` | Structural/schema and configured format checks only |
| Draft 2020-12 shared schema vectors | Node Ajv 8 / Ajv 2020-12 + ajv-formats | PASS 10/10 | Same CI run and commit | Structural/schema and configured format checks only |

These results do not prove duplicate-key rejection, strict UTF-8 handling, NaN/Infinity rejection, depth/payload limits, JCS correctness, semantic expiry, DNS enforcement, filesystem safety, evidence authenticity or isolation.

## Required parser-hardening matrix

| Test ID | Input / condition | Expected outcome | Result | Evidence |
|---|---|---|---|---|
| PARSE-001 | Duplicate key at root object | Reject before schema/policy | NOT RUN | TBD |
| PARSE-002 | Duplicate key in nested object | Reject before schema/policy | NOT RUN | TBD |
| PARSE-003 | Malformed/truncated UTF-8 | Reject before JSON parser | NOT RUN | TBD |
| PARSE-004 | Invalid UTF-8 continuation/overlong/surrogate encoding | Reject before JSON parser | NOT RUN | TBD |
| PARSE-005 | NaN, Infinity, -Infinity tokens | Reject; no non-standard numeric values | NOT RUN | TBD |
| PARSE-006 | Payload exactly at configured byte limit | Accept if otherwise valid | NOT RUN | TBD |
| PARSE-007 | Payload one byte over configured byte limit | Reject before parse | NOT RUN | TBD |
| PARSE-008 | Nesting at configured maximum | Accept if otherwise valid | NOT RUN | TBD |
| PARSE-009 | Nesting one level over maximum | Reject deterministically | NOT RUN | TBD |
| PARSE-010 | Excessive string/member/array/numeric-token limits | Reject at documented boundary | NOT RUN | TBD |
| PARSE-011 | Parser error response | Bounded diagnostic; no payload/secret reflection | NOT RUN | TBD |

Numeric limits must be selected and justified before tests can pass. Do not invent a limit after observing a failing test.

## Semantic and conformance tests

| Area | IDs | Result | Evidence / notes |
|---|---|---|---|
| Schema structural validation | SCH-004 | PASS (10/10 shared vectors) | Dual-validator CI above |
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

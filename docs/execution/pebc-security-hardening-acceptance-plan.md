# PEBC Security Hardening & Formal Acceptance

- **Phase:** 2A (pre-Python-interface gate)
- **Status:** BLOCKED — P2A-02 parser and P2A-03 JCS interoperability passed; remaining acceptance evidence pending
- **Date:** 2026-12-09
- **Contract under review:** PEBC v0.1.0-draft

## 1. Objective

Produce an auditable, internally consistent Acceptance Package for the Provider-neutral Execution Broker Contract (PEBC), canonical JSON Schema, provider conformance suite and execution threat model. The package must distinguish implemented controls, executed tests, documentary decisions, unresolved assumptions and formal approvals.

This phase is deliberately separate from Python Interface design. It does not implement a broker, provider adapter, runtime, worker, isolation backend or production execution path.

## 2. Scope and workstreams

### WS-1 — Strict input parsing and resource limits (P0)

Implementation is introduced in `src/delegate/strict_json.py`; unit tests are in `tests/test_strict_json.py`. The parser is an ingress primitive only; callers must still perform schema validation, semantic validation and deterministic policy evaluation.

Required behavior:
- Accept raw bytes only; reject malformed UTF-8, including truncated sequences, invalid continuation bytes, overlong encodings and surrogate encodings.
- Reject duplicate decoded object member names at every nesting level (including keys equivalent after JSON escape decoding).
- Reject NaN, Infinity, -Infinity and numeric tokens that overflow to non-finite floating-point values.
- Enforce raw payload bytes before decoding/parsing.
- Enforce maximum nesting before invoking the JSON decoder; a root container has depth 1.
- Enforce decoded string/key length, per-object member count, per-array item count and numeric-token length.
- Emit stable bounded error codes; never reflect payload content or secrets.
- Required order: byte-size gate → strict UTF-8 decode → pre-parse depth check → duplicate-aware JSON parse/non-finite and numeric-token checks → post-parse string/array limits → schema validation → semantic validation → policy admission.

Prototype defaults (not normative PEBC limits; require review before acceptance):
| Limit | Default |
|---|---:|
| Raw payload | 1,048,576 bytes |
| Container depth | 64 |
| Decoded string/key | 262,144 Unicode code points |
| Object members | 4,096 per object |
| Array items | 4,096 per array |
| Numeric token | 128 source characters |

### WS-2 — RFC 8785 JCS interoperability (P0)

Two language/runtime-distinct implementations and a pinned test harness have been prepared:
- Python: `rfc8785==0.1.4`, Python 3.12 in the dedicated CI job.
- JavaScript: `canonicalize@2.1.0`, Node.js 22.
- Nine golden vectors: three based on RFC 8785 examples and six PEBC-specific cases.
- Python `hashlib` and Node.js `node:crypto` independently calculate SHA-256.
- The harness compares each canonical byte sequence against golden UTF-8 bytes, then compares the Python and Node outputs byte-for-byte and digest-for-digest.
- CI emits a JSON evidence report containing package/runtime versions, vector provenance, canonical bytes (hex/Base64) and both digests.

The strict ingress parser rejects malformed UTF-8, duplicate names, non-finite numbers and invalid Unicode before the canonicalization step. The JCS packages are not treated as PEBC ingress validators. P2A-03 passed 9/9 vectors in CI run 48277936065; see the Acceptance Package JCS report and retained artifact.

Required evidence: successful pinned CI run, retained machine-readable output, and review of canonicalization/digest boundary. A digest-only match is insufficient.

### WS-3 — Network security decision (P0)

**P2A-04 design output completed as a proposed decision.** See the Acceptance Package network-security-decision.md and proposed ADR-0004. The decision defines a two-layer boundary (external network deny plus separately administered Egress Gateway), exact destination tuples, IDNA2008/IP normalization, complete A/AAAA/CNAME validation, connection-time pinning, IANA registry-based address classification, metadata/control-plane deny routes, NAT64 constraints, redirect/CONNECT behavior, UDP/QUIC denial, audit privacy and fail-closed behavior.

The conformance catalog now maps NET-001..NET-016 to P0/P1/P2/P3 test profiles. These are specifications, not executed provider tests. The TLS pass-through limitation is explicit: CONNECT authority/IP/port can be enforced, but encrypted inner HTTP Host/path cannot be inspected without TLS termination. Independent security review and formal ADR-0004 approval were confirmed on 2026-12-09 and recorded in ADR-0004; approval metadata transcription and PEBC package-level acceptance remain pending.

### WS-4 — Lifecycle and identity semantics (P0/P1)

P2A-05 semantics are recorded in the PEBC lifecycle contract/schema. P2A-05B adds a runtime-independent in-memory reference model, 54 executable expected-outcome vectors and focused race/boundary tests. CI proves the model and vector results only; no provider lifecycle behavior is executed. Independent human re-review and P1/P2 provider failure-injection remain required.

### WS-5 — Named risk ownership (P1)

Every Critical/High risk requires a named accountable individual, ISO 8601 due date, treatment, closure evidence, reviewer and residual-risk disposition. Names/dates remain TBD until confirmed; do not invent them. Critical worker-to-control-plane reachability or unknown mandatory isolation evidence cannot be accepted.

### WS-6 — Concrete topology and threat-model review (P1)

Select a real deployment topology for the trusted control plane, broker, provider adapter/control plane, per-job worker, workspace/artifact service, credential broker, egress gateway, evidence store and independent verifier. Record admin ownership, identity, network reachability, data flows, secrets, trust boundaries, failure modes, logging and evidence provenance.

The current Codespaces Docker endpoint is not qualified. The broker must not be colocated with worker-reachable raw Docker socket access. Per-job ephemeral VM/microVM or a separately administered execution service remains a preferred direction, not an accepted decision.

### WS-7 — Cross-artifact reconciliation and formal acceptance (P2)

Resolve contract/schema/conformance/threat-model mismatches; map normative requirements to tests or justified rationale; pin artifact digests; obtain explicit attributable approvals; record dissent, conditions, waivers, expiry and residual risk.

## 3. Acceptance Package

Controlled artifacts are maintained under `docs/acceptance/pebc-v0.1.0/`:
- `README.md`: manifest, scope, status and evidence index.
- `test-results.md`: parser, schema, conformance and CI evidence.
- `jcs-interoperability-report.md`: RFC 8785 cross-implementation evidence.
- `network-security-decision.md`: DNS/redirect/IP/metadata decisions.
- `risk-register.md`: named Critical/High owners, dates and treatments.
- `topology-decision.md`: broker/provider topology and trust boundaries.
- `formal-acceptance.md`: version-pinned sign-off.

## 4. Exit criteria (all mandatory)

1. Strict parser suite passes positive/negative vectors and configured limits.
2. Two independent JCS implementations produce identical canonical bytes and SHA-256 digests.
3. Network decision is approved, normative and testable, with enforcement points and bypass cases explicit.
4. Lifecycle/idempotency/retry/lease/attempt/termination semantics are reconciled and covered by conformance IDs.
5. Every Critical/High risk has a named owner, due date, treatment, evidence and disposition.
6. A concrete broker/provider topology is selected; trust boundaries and data flows are documented.
7. Threat model is reviewed against that topology; no unresolved Critical/High contradiction or unowned risk remains.
8. PEBC, Schema, Conformance Suite and Threat Model versions/digests are pinned and cross-artifact review is closed.
9. Required reviewers explicitly accept the package with attributable, dated approvals.
10. No criterion is satisfied by unexecuted tests, role-only ownership, proposed architecture or provider self-attestation.

## 5. Explicit non-goals and safety constraints

- No Python Interface implementation or API binding design.
- No broker service, provider adapter, worker, container, VM or Agent implementation.
- No Docker qualification or use of the current Codespaces Docker socket as a security boundary.
- No canary, escape test, hostile workload, credential canary or real provider security test is authorized.
- Offline parser/JCS tests are permitted as software validation; provider-facing or isolation tests require separate written scope, disposable target, rollback/termination plan, safety review and explicit authorization.
- Mock-only remains the sole permitted execution mode; real dispatch remains DENIED.

## 6. Governance

- Phase owner: Project Owner (named individual confirmation required).
- Security review: Security Lead (named individual confirmation required).
- Runtime/topology review: Runtime Platform Lead (named individual confirmation required).
- Gate: P2A-GATE, fail-closed. Any blocked criterion blocks the gate.

## 7. Current status

**BLOCKED.** P2A-02 strict parser unit tests passed in CI run [48272627283](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48272627283). P2A-03 passed 9/9 golden vectors with exact cross-implementation canonical-byte and SHA-256 parity in CI run [48277936065](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065); evidence artifact [16270985824](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065/artifacts/16270985824). Network decision ADR-0004 is accepted. P2A-05 lifecycle semantics are drafted but require independent review. Topology-specific assurance, named owners/dates and digest-pinned package acceptance remain incomplete. Network semantics, topology-specific assurance, named owners/dates and formal acceptance remain incomplete.


## P2A-05B result

The offline lifecycle reference model passes all 54 vectors. CI run [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) passed 8/8 jobs; 111 tests passed on Python 3.11, 3.12 and 3.13. P2A-05 remains IN_PROGRESS pending independent human re-review and provider-specific tests; P2A-GATE remains BLOCKED.

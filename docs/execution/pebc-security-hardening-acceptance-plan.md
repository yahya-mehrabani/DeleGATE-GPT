# PEBC Security Hardening & Formal Acceptance

- **Phase:** 2A (pre-Python-interface gate)
- **Status:** BLOCKED — P2A-02 parser unit tests passed; remaining acceptance evidence pending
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

The payload ceiling and pre-parse depth check bound decoder input and recursion. Object/array/string post-parse checks are defense-in-depth and are not a substitute for the overall byte ceiling. Review defaults against PEBC resource ceilings and actual provider limits before declaring them normative.

Required evidence: tests, exact vectors, expected rejection stage, actual CI result, Python version, commit and review of limit rationale. A schema validator alone is not parser-hardening evidence.

### WS-2 — RFC 8785 JCS interoperability (P0)

- Adopt RFC 8785 JSON Canonicalization Scheme as normative, or explicitly decide otherwise before implementation.
- Use at least two independently maintained implementations in different language/runtime stacks.
- Run the same positive and negative vector corpus against both.
- Compare canonical UTF-8 bytes exactly, then compare SHA-256 digests.
- Include property-order permutations, nested objects/arrays, Unicode/escaping, number serialization boundaries, negative zero and invalid inputs.
- Bind digest construction to the exact accepted schema/version and immutable Job Specification; document the canonicalized object boundary.
- Never normalize or repair invalid input before digesting.

Required evidence: implementation names/versions, vector provenance, canonical bytes, SHA-256 outputs, cross-implementation comparison and CI logs. A single implementation's self-test is insufficient.

### WS-3 — Network security decision (P0)

Resolve IDNA2008 normalization; DNS/CNAME/multiple A/AAAA answers, rebinding and connection-time pinning; IPv4/IPv6/mapped forms and zone IDs; private/link-local/unique-local/multicast/unspecified/reserved and provider metadata ranges; redirects and every-hop revalidation; proxies/CONNECT/DoH; UDP/QUIC and direct-IP access; authorized destination tuple; and privacy-safe decision logging.

Egress remains deny-by-default. Enforcement must be outside worker control; application-layer checks alone are insufficient.

### WS-4 — Lifecycle and identity semantics (P0/P1)

Reconcile principal-scoped idempotency, same-key/different-spec behavior, concurrent submissions, job/attempt identity, bounded retries, lease/expiry/clock skew, heartbeat and reconciliation, state transitions, cancellation versus confirmed termination, idempotent close/cleanup, quarantine and credential revocation. Every rule maps to stable conformance IDs.

### WS-5 — Named risk ownership (P1)

Every Critical/High risk requires a named accountable individual, ISO 8601 due date, treatment, closure evidence, reviewer and residual-risk disposition. Names/dates remain TBD until confirmed; do not invent them. Critical worker-to-control-plane reachability or unknown mandatory isolation evidence cannot be accepted.

### WS-6 — Concrete topology and threat-model review (P1)

Select a real deployment topology for the trusted control plane, broker, provider adapter/control plane, per-job worker, workspace/artifact service, credential broker, egress gateway, evidence store and independent verifier. Record admin ownership, identity, network reachability, data flows, secrets, trust boundaries, failure modes, logging and evidence provenance.

The current Codespaces Docker endpoint is not qualified. The broker must not be colocated with worker-reachable raw Docker socket access. Per-job ephemeral VM/microVM or a separately administered execution service remains a preferred direction, not an accepted decision.

### WS-7 — Cross-artifact reconciliation and formal acceptance (P2)

Resolve contract/schema/conformance/threat-model mismatches; map normative requirements to tests or justified rationale; pin artifact digests; obtain explicit attributable approvals; record dissent, conditions, waivers, expiry and residual risk.

## 3. Acceptance Package

Controlled artifacts are maintained under `docs/acceptance/pebc-v0.1.0/`:

| Artifact | Purpose | Current state |
|---|---|---|
| `README.md` | Manifest, scope, status and evidence index | Draft |
| `test-results.md` | Parser, schema, conformance and CI evidence | Partial; parser unit tests passed; limits provisional |
| `jcs-interoperability-report.md` | RFC 8785 cross-implementation evidence | Not started |
| `network-security-decision.md` | DNS/redirect/IP/metadata decisions | Open |
| `risk-register.md` | Named Critical/High owners, dates and treatments | Incomplete |
| `topology-decision.md` | Broker/provider topology and trust boundaries | Open |
| `formal-acceptance.md` | Version-pinned sign-off | Not accepted |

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

**BLOCKED.** The strict parser implementation and unit tests passed in CI run [48272315425](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48272315425) across Python 3.11, 3.12 and 3.13. Default limits are provisional and still require review. JCS interoperability, network enforcement, topology-specific assurance, named owners/dates and formal acceptance remain incomplete.

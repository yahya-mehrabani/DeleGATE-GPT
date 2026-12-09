# PEBC Security Hardening & Formal Acceptance

- **Phase:** 2A (pre-Python-interface gate)
- **Status:** BLOCKED — plan and evidence-package scaffold established; mandatory evidence incomplete
- **Date:** 2026-12-09
- **Contract under review:** PEBC v0.1.0-draft
- **Branch baseline:** `19992c7cd534d9b64484b34e9babc16b22970147`

## 1. Objective

Produce an auditable, internally consistent Acceptance Package for the Provider-neutral Execution Broker Contract (PEBC), canonical JSON Schema, provider conformance suite and execution threat model. The package must make it possible for reviewers to distinguish implemented controls, executed tests, documentary decisions, unresolved assumptions and formal approvals.

This phase is deliberately separate from Python Interface design. It does not implement a broker, provider adapter, runtime, worker, isolation backend or production execution path.

## 2. Scope and workstreams

### WS-1 — Strict input parsing and resource limits (P0)

Implement and test a strict ingress parsing boundary before schema validation or policy admission.

Required cases:
- Duplicate object member names at every nesting level: reject; do not silently keep first or last value.
- Malformed UTF-8, including truncated sequences, invalid continuation bytes, overlong encodings and surrogate encodings: reject before JSON parsing.
- Non-standard numeric constants NaN, Infinity and -Infinity: reject.
- Maximum raw payload bytes: enforce before allocating/parsing the full object.
- Maximum nesting depth: enforce deterministically and fail closed.
- Define limits for string length, object members, array elements and numeric token length if required by the implementation threat model.
- Parser errors must be bounded, non-reflective and free of secret/payload dumps.
- Validation order must be explicit: byte-size gate → strict UTF-8 decode → duplicate-aware JSON parse/non-finite rejection/depth and token limits → schema validation → semantic validation → policy admission.

Required evidence: test code, exact vectors, expected rejection stage, actual results, runtime/library versions and CI run links. A schema validator alone is not parser-hardening evidence.

### WS-2 — RFC 8785 JCS interoperability (P0)

- Adopt RFC 8785 JSON Canonicalization Scheme as the normative canonicalization rule, or document an explicit decision to reject/change it before implementation.
- Use at least two independently maintained implementations in different implementation stacks.
- Run the same positive and negative vector corpus against both implementations.
- Compare canonical UTF-8 bytes exactly, then compare SHA-256 digests.
- Include property-order permutations, equivalent representations, Unicode/escaping, number serialization boundaries, negative zero and invalid inputs as appropriate to RFC 8785.
- Bind digest construction to the exact accepted schema/version and the immutable Job Specification; document whether envelope fields are included.
- Never normalize or repair invalid input before digesting in a way that changes security meaning.

Required evidence: implementation names/versions, vector provenance, canonical bytes, SHA-256 outputs, cross-implementation comparison and CI logs. A single implementation's self-test is insufficient.

### WS-3 — Network security decision (P0)

Resolve the logical contract and enforcement semantics for:
- IDNA2008 hostname normalization and case/trailing-dot handling.
- DNS resolution, CNAME chains, multiple A/AAAA answers, rebinding and connection-time address pinning.
- IPv4, IPv6, IPv4-mapped IPv6, zone identifiers and unusual textual address forms.
- Loopback, private, link-local, unique-local, multicast, unspecified, reserved and provider-specific metadata/service ranges.
- Redirects, redirect loops, scheme/port changes, cross-origin redirects and revalidation at every hop.
- HTTP CONNECT, proxies, alternate protocols, UDP/QUIC and direct-IP access.
- DNS-over-HTTPS or worker-controlled resolvers.
- Whether policy authorizes hostname, resolved address, port, transport and application protocol as one bound tuple.
- Logging that records decisions without leaking credentials or sensitive query data.

Default posture remains deny-by-default. The decision must identify which controls are enforced by the broker, external egress proxy/firewall and provider substrate. Application-layer checks alone are not a substitute for network enforcement outside worker control.

### WS-4 — Lifecycle and identity semantics (P0/P1)

Reconcile the contract, schema, conformance catalog and threat model for:
- authenticated-principal-scoped idempotency;
- same idempotency key with same versus different specification digest;
- atomic concurrent submission and provider response loss;
- job identity versus attempt identity;
- bounded retry policy and retryable/non-retryable failures;
- lease issue, renewal, expiry, clock skew and partition behavior;
- heartbeat loss and reconciliation;
- legal state transitions and stale/out-of-order callbacks;
- cancel-requested versus termination-confirmed;
- close/cleanup idempotency and quarantine after uncertain termination or cleanup;
- credential revocation on every terminal and uncertain path.

Every semantic rule must map to a stable conformance test ID and expected evidence.

### WS-5 — Named risk ownership (P1)

For every Critical and High risk:
- assign one named accountable individual (a role alone is not sufficient);
- record a due date in ISO 8601 date form;
- document mitigation, evidence required, status and residual risk;
- identify reviewer and risk acceptance authority;
- prohibit adapter authors from self-approving their own isolation evidence.

Names and dates are intentionally blank/TBD until confirmed by the project owner. Do not invent identities or deadlines. Critical risks involving worker-to-control-plane reachability or unknown mandatory isolation evidence cannot be accepted.

### WS-6 — Concrete topology and threat-model review (P1)

Select a real deployment topology for:
- trusted control plane and policy engine;
- broker service and provider adapter;
- provider control plane and administrative credentials;
- per-job worker environment;
- workspace and artifact services;
- credential broker;
- network egress enforcement;
- evidence/audit store;
- independent verifier and human approval boundary.

For each component, record deployment/admin ownership, identity, network reachability, data flows, secrets, trust boundary, failure modes, logging and evidence source. Review the threat model against the selected topology and exact provider configuration.

The current Codespaces Docker endpoint is not qualified. The broker must not be colocated with worker-reachable raw Docker socket access. A per-job ephemeral VM/microVM or separately administered execution service remains the preferred design direction, not an accepted topology decision.

### WS-7 — Cross-artifact reconciliation and formal acceptance (P2)

- Resolve all contract/schema/conformance/threat-model mismatches.
- Ensure every normative PEBC requirement maps to schema/semantic validation, conformance tests or an explicit justified non-testable rationale.
- Record exact artifact versions and content digests in the package manifest.
- Obtain explicit approvals from the required accountable reviewers.
- Record dissent, conditions, waivers, expiry and residual risk. No silent or implied acceptance.

## 3. Acceptance Package

Controlled artifacts are maintained under `docs/acceptance/pebc-v0.1.0/`:

| Artifact | Purpose | Initial state |
|---|---|---|
| `README.md` | Package manifest, scope, status and evidence index | Draft |
| `test-results.md` | Parser, schema, conformance and CI evidence | Partial baseline |
| `jcs-interoperability-report.md` | RFC 8785 cross-implementation evidence | Not started |
| `network-security-decision.md` | Normative DNS/redirect/IP/metadata decisions | Open |
| `risk-register.md` | Named Critical/High owners, dates, treatments and residual risk | Incomplete |
| `topology-decision.md` | Selected real broker/provider topology and trust-boundary review | Open |
| `formal-acceptance.md` | Version-pinned review and sign-off record | Not accepted |

## 4. Exit criteria (all mandatory)

1. Strict parser test suite passes all positive/negative vectors and configured limits.
2. Two independent JCS implementations produce identical canonical bytes and SHA-256 digests for the complete accepted vector set.
3. Network decision is approved, normative and testable; enforcement points and bypass cases are explicit.
4. Lifecycle, idempotency, retry, lease, attempt and termination semantics are reconciled across artifacts and covered by conformance IDs.
5. Every Critical/High risk has a named individual owner, due date, treatment, evidence and explicit disposition.
6. A concrete broker/provider topology is selected; trust boundaries and data flows are documented.
7. Threat model is reviewed against that topology; no unresolved Critical/High contradiction or unowned risk remains.
8. PEBC, Schema, Conformance Suite and Threat Model versions/digests are pinned and cross-artifact review is closed.
9. Required reviewers explicitly accept the package; approvals are attributable and dated.
10. No acceptance criterion is satisfied by an unexecuted test, a role-only owner, a proposed architecture, or a provider self-assertion.

## 5. Explicit non-goals and safety constraints

- No Python Interface implementation or API binding design in this phase.
- No broker service, provider adapter, worker, container, VM or Agent implementation.
- No Docker qualification or use of the current Codespaces Docker socket as a security boundary.
- No canary, escape test, hostile workload, credential canary or real provider security test is authorized by this phase plan.
- Offline parser/JCS tests are permitted as software validation; provider-facing or isolation tests require separate written scope, disposable target, rollback/termination plan, safety review and explicit authorization.
- Mock-only remains the sole permitted execution mode; real dispatch remains DENIED.

## 6. Governance

- Phase owner: Project Owner (named individual confirmation required in acceptance package).
- Security review: Security Lead (named individual confirmation required).
- Runtime/topology review: Runtime Platform Lead (named individual confirmation required).
- Gate: P2A-GATE, fail-closed.
- A blocked criterion blocks the gate; schedule pressure does not convert unknown evidence into a pass.

## 7. Current status

**BLOCKED.** This plan and the package templates are documentation scaffolding. Existing dual-validator CI is recorded only as a structural baseline (Python jsonschema 10/10 and Ajv 10/10 on the shared vectors in CI run 48267289803). Parser-hardening, JCS interoperability, network enforcement, topology-specific assurance, named owners/dates and formal acceptance have not been completed.

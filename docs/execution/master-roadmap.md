# DeleGATE — Master roadmap

**Status:** working proposal; architecture/charter decisions are not accepted. **Date:** 2026-12-09. **Baseline:** 96502f50c281c5e4914f61d6d8bfce19c25b3ed3.

## Baseline
The baseline tree contained only README.md and LICENSE. No source, package stack, tests, CI, devcontainer, charter, decision register or research corpus existed. README links to docs/charter.md and docs/decision-register.md, both absent. License is Apache-2.0. No local checkout or target host could be inspected. No merge to main has been made.

## Phases
| Phase | Goal | Status |
|---|---|---|
| 0 | Repository discovery/bootstrap | PASSED for available read-only discovery; one untracked item remains unidentified |
| 1 | Research and three Track syntheses | CONDITIONAL: partial documentary research; 33 expected reports absent |
| 2 | Architecture/contracts/threat model | IN PROGRESS: design artifacts drafted; formal acceptance delegated to Phase 2A |
| 2A | PEBC Security Hardening & Formal Acceptance | BLOCKED: P2A-05B offline reference model passes; independent human re-review, P1/P2 provider evidence, topology, risk ownership and package sign-off pending |
| 3 | Execution/isolation foundation | BLOCKED for real workers; mock-only |
| 4 | Diagnostics/evidence registry | PARTIAL: target report and Docker metadata reviewed; persistence pending |
| 5 | Delegation MVP | PARTIAL: mock DAG only |
| 6 | Benchmarks/selector evaluation | NOT STARTED |
| 7 | Onboarding/drift | NOT STARTED |
| 8 | Release readiness | NOT READY |

## Direction
Propose a modular monolith with distinct orchestration, deterministic policy, agent adapter, model/provider identity, runtime supervisor, workspace provisioner, isolation provider, evidence registry, diagnostics, evaluation and audit. Mock-only until isolation is operationally verified. Python 3.11+ is a reversible prototype experiment, not an accepted stack.

## Safety and execution controls
Deterministic tests independent of provider credentials; CI Python 3.11–3.13; static review of process args, environment allowlists, paths, policy and redaction. Security probes only in disposable enforced isolation. CI does not establish Codespaces isolation. Work on this branch; user authorized push, but no merge, tag, release or deployment. Current Codespaces Docker endpoint remains unqualified and must never be exposed to workers.

## Phase 2A — PEBC Security Hardening & Formal Acceptance

The phase plan is `docs/execution/pebc-security-hardening-acceptance-plan.md`; the controlled package is `docs/acceptance/pebc-v0.1.0/`.

**Current status:** BLOCKED. P2A-02 strict parser code and unit tests passed in CI run [48272627283](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48272627283). P2A-03 passed in CI run [48277936065](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065): 9/9 RFC/PEBC vectors produced exact canonical-byte and SHA-256 parity between Python rfc8785 0.1.4 and Node canonicalize 2.1.0. The evidence artifact is [16270985824](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065/artifacts/16270985824). Prototype parser limits remain subject to review. P2A-04 ADR-0004 is reported formally approved; lifecycle semantics are in progress. Named risk owners/due dates, topology-specific threat review and package-level approvals remain outstanding. No provider enforcement has been tested.

P2A-04 is recorded as an accepted architecture decision in ADR-0004 and the Acceptance Package network decision. It requires worker-default-deny at an external network boundary plus a separately administered application-aware gateway, gateway-owned DNS, complete A/AAAA/CNAME validation, connection pinning, IANA registry classification, per-hop redirect checks, CONNECT restrictions, UDP/QUIC denial and fail-closed behavior. NET-001..NET-016 define conformance coverage. No gateway/provider tests or operational enforcement have been run; topology-specific evidence and package-level acceptance remain outstanding.

**Exit gate:** all parser-hardening and JCS tests pass; network semantics are decided and testable; lease/retry/attempt/termination semantics are reconciled; a real broker/provider topology is selected and threat-modelled; every Critical/High risk has a named individual owner, due date, treatment and disposition; cross-artifact contradictions are closed; and required reviewers record explicit acceptance. A missing, unknown or unverified security-critical item keeps the gate BLOCKED.

**Safety boundary:** Python Interface remains NOT STARTED and gated by P2A acceptance. Real worker dispatch remains DENIED; mock-only remains the sole permitted execution mode. No container, VM, Agent, Canary, escape test or real security test is authorized by this phase. Any future P3 test requires its own written scope, disposable target, rollback plan, safety review and explicit authorization.


P2A-05 Independent Lifecycle Semantics Review: baseline fc5cd0c received CONDITIONAL FAIL with 3 Critical, 4 High and 1 Medium findings. Proposed amendments for broker fencing, provider idempotency, cancellation/retry arbitration, termination evidence, operation ID binding and monitor epochs are now in the contract/schema and 35 lifecycle fixtures. Final CI [48315497387](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48315497387) passed 7/7 jobs; 51 unit tests passed on each Python version, both schema validators and JCS passed, and lifecycle fixtures passed structural integrity. The P0 deterministic reference model and P1/P2 provider failure-injection remain NOT RUN. P2A-05 remains IN_PROGRESS / remediation required.


## P2A-05B — Executable Lifecycle Reference Model

The runtime-independent in-memory reference model is implemented in `src/delegate/lifecycle_reference.py`. All 54 lifecycle vectors execute through `scripts/run-lifecycle-reference-model.py`; focused tests cover CAS race arbitration, broker epoch/quorum fencing, provider-create replay, lease expiry, heartbeat replay, termination evidence and readiness/lease-before-launch.

CI [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) passed 8/8 jobs and 111 unit tests on Python 3.11, 3.12 and 3.13. This does not implement a broker, durable store, provider adapter or real execution. The original review remains CONDITIONAL FAIL pending Independent Human Review and P1/P2 provider failure-injection.

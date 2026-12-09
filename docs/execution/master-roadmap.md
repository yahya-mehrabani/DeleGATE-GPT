# DeleGATE — Master roadmap

**Status:** working proposal; architecture/charter decisions are not accepted. **Date:** 2026-12-09. **Baseline:** 96502f50c281c5e4914f61d6d8bfce19c25b3ed3.

## Baseline
The baseline tree contained only README.md and LICENSE. No source, package stack, tests, CI, devcontainer, charter, decision register or research corpus existed. README links to docs/charter.md and docs/decision-register.md, both absent. License is Apache-2.0. No local checkout or target host could be inspected. main is unchanged.

## Phases
| Phase | Goal | Status |
|---|---|---|
| 0 | Repository discovery/bootstrap | CONDITIONAL: remote baseline known; Codespace diagnostics prepared, awaiting user run |
| 1 | Research and three Track syntheses | CONDITIONAL: partial documentary research; 33 expected reports absent |
| 2 | Architecture/contracts/threat model | CONDITIONAL: proposal only |
| 3 | Execution/isolation foundation | BLOCKED for real workers; mock-only |
| 4 | Diagnostics/evidence registry | PARTIAL: collector committed, target report and persistence pending |
| 5 | Delegation MVP | PARTIAL: mock DAG only |
| 6 | Benchmarks/selector evaluation | NOT STARTED |
| 7 | Onboarding/drift | NOT STARTED |
| 8 | Release readiness | NOT READY |

## Direction
Propose a modular monolith with distinct orchestration, deterministic policy, agent adapter, model/provider identity, runtime supervisor, workspace provisioner, isolation provider, evidence registry, diagnostics, evaluation and audit. Mock-only until isolation is operationally verified. Python 3.11+ is a reversible prototype experiment, not an accepted stack.

## Validation and controls
Deterministic tests independent of provider credentials; CI Python 3.11–3.13; static review of process args, environment allowlists, paths, policy and redaction. Security probes only in disposable enforced isolation. CI does not establish Codespaces isolation. Work on this branch; user authorized push, but no merge, tag, release or deployment.

## Next user action
Run `python scripts/codespace-diagnostics.py --output /tmp/delegate-codespace-diagnostics.json` in the Codespace and share the printed JSON. The collector is read-only and does not execute agent CLIs or access secrets. Do not start real workers.

## Blockers
Accepted charter/register absent; target OS/kernel/runtime unknown; installed CLI versions/auth/ToS/quota unknown; research corpus absent; no real-agent or isolation canary tests; no subagents available (work is sequential).

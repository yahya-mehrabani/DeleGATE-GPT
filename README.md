<div align="center">

# DeleGATE

### Discover · Evaluate · Leverage · Execute

**The right agent. The right task. The best outcome.**

A capability-driven platform for discovering, evaluating, and orchestrating AI coding agents.

</div>

---

## What is DeleGATE?

DeleGATE aims to make multi-agent software engineering **measurable, reliable, and repeatable**. It helps developers understand what each AI coding agent can do, select a suitable agent for each task, coordinate parallel work, and independently verify results.

Instead of assigning permanent roles to specific tools, DeleGATE uses **observed capabilities and task requirements** to guide delegation.

## Core principles

- **Evidence over assumptions** — distinguish advertised features from capabilities demonstrated in practice.
- **Task-based selection** — choose agents for the task, not by fixed role or reputation.
- **Bounded autonomy** — give agents only the permissions they need, limited to explicit scope.
- **Isolated execution** — separate concurrent work and review changes before integration.
- **Independent verification** — use tests, builds, and review as quality gates.
- **Traceability** — preserve configurations, decisions, and outcomes for reproducible evaluations.

## Planned capabilities

| Area | Goal |
|---|---|
| Discovery & onboarding | Detect agent CLIs, versions, models, tools, and constraints |
| Diagnostics | Evaluate implementation, debugging, testing, architecture, review and other tasks |
| Capability profiles | Build versioned profiles from repeatable results, not assumptions |
| Smart delegation | Match tasks to requirements and support parallel/competitive execution |
| Execution controls | Apply scoped permissions, workspace isolation, and explicit quality gates |
| Run history | Track context, configurations, validation results, cost and timing where available |

## Initial integration candidates

- **Claude Code / Claude Agent SDK** — a candidate adapter and reference agent loop.
- **OpenAI Codex CLI** — an independently selectable worker.
- **Google Antigravity CLI** — a candidate worker; support is not verified.
- **Agent Client Protocol (ACP)** — a possible interoperability layer where supported.

These are candidates, not fixed role assignments or current compatibility claims. No real agent adapter is enabled in the current prototype.

## Current implementation status

This repository contains an early Python reference prototype, research and architecture proposals. It is **not a production-ready orchestrator**.

Implemented:
- Deterministic fail-closed dispatch policy.
- No-op mock worker and CLI smoke path.
- Configuration fingerprinting and in-memory capability evidence registry.
- Mock-only DAG validation and workflow execution.
- Unit tests and GitHub Actions matrix for Python 3.11–3.13.

Not implemented:
- Real coding-agent adapters or process supervisor.
- Enforced worker isolation or host security canaries.
- Persistent profiles/workflow store, live diagnostics, production delegation, benchmarks or release packaging.

**Real worker dispatch is deliberately denied.** Caller-supplied isolation metadata is not enough to enable execution. No host/runtime/isolation configuration has been verified for DeleGATE.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
pytest

delegate mock-run --task-id demo --worker-id mock-1 --objective "demonstrate the safe mock path"
delegate policy-check --task-id demo --worker-id worker-1 --fingerprint local-config
```

The mock worker performs no repository reads or writes and invokes no agent. The policy-check example is expected to be denied with `ISOLATION_UNVERIFIED`.

The mock DAG and evidence registry are currently Python APIs; see `docs/implementation/phase-4-diagnostics-and-profiles.md` and `docs/implementation/phase-5-delegation-mvp.md`.

## Roadmap and decisions

See:
- `docs/execution/master-roadmap.md`
- `docs/execution/task-ledger.md`
- `docs/architecture/overview.md`
- `docs/architecture/threat-model.md`
- `docs/research/phase-1/synthesis/`
- `docs/release/phase-8-release-readiness.md`

The original charter and decision register were not present in the baseline repository. Current architecture documents are proposals and remain subject to project-owner review.

## License

DeleGATE is released under the [Apache License 2.0](LICENSE).

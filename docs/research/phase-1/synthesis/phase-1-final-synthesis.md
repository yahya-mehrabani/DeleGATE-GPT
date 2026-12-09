# Phase 1 — Cross-track synthesis

**Status: CONDITIONAL / incomplete.**

1. Separate orchestration, agent adapters, model/provider, runtime/process supervisor, workspace, isolation, policy, evidence, evaluation and selection.
2. Headless output is not a security boundary; workspace separation is not execution isolation.
3. Operational and task-quality evidence must be distinct.
4. Manual and deterministic selection suffice initially; model selector is not justified.
5. External projects contribute patterns/protocol ideas only after source, license, maintenance and security review.

Architecture options: **A modular monolith** (proposal, simplest deployable unit, requires worker isolation); **B embed workflow framework** (durable workflow patterns, adds coupling, no sandbox); **C distributed control plane** (multi-host potential, more deployment/identity/network risk than current evidence justifies). Option A is a prototype proposal, not accepted permanent design.

Gaps: original 33 external reports absent; no accepted charter/register; no installed CLI versions/provider terms; no target host/isolation test; no task-quality data; some upstream repository fetches failed.

**Gate 1: CONDITIONAL / NOT PASSED.** Continue only independent architecture proposals and mock-only code.

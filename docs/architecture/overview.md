# Proposed architecture overview

**Proposal only; not accepted charter/ADR.**

## Constraints
Orchestrator is a role, not a Claude Code dependency. Agent adapter, model/provider, runtime supervisor, workspace provisioner, isolation envelope and policy are distinct. Worktree/prompt is not a sandbox. Deterministic policy is authoritative and fail-closed. Unknown evidence remains Unknown; worker output is untrusted; consequential changes require human acceptance.

## Modular monolith
```mermaid
flowchart TD
 CLI[CLI/API] --> APP[Orchestrator]
 APP --> POLICY[Deterministic Policy]
 APP --> SELECT[Manual / Rule Selector]
 APP --> TASKS[Task Store]
 APP --> CAP[Evidence Registry]
 APP --> WS[Workspace Provisioner]
 APP --> SUP[Runtime Supervisor]
 SUP --> ISO[Isolation Provider]
 SUP --> ADAPTER[Agent Adapters]
 ADAPTER --> AGENTS[Agent CLIs/APIs]
 APP --> ART[Artifacts and Patches]
 APP --> EVAL[Validation/Evaluation]
 APP --> AUDIT[Audit and Events]
```
All may initially run in one process; this is boundaries, not distributed deployment.

## Dispatch
Validate task/context; resolve pin/rule; evaluate eligibility; create and verify isolation; refuse on failure; launch via argument arrays/minimal env; capture bounded output; deadline/cancel/reap; validate untrusted artifacts; human acceptance. Current prototype only supports mock policy and no-op mock; no process supervisor, workspace or isolation provider exists.

Codespaces devcontainer may standardize development dependencies but is not a worker security boundary.

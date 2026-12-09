# Track B — Project landscape synthesis

**2026-12-09; partial source/repository inspection; no code copied/dependency added.**

| Project | Observed scope | License/status signal | Recommendation |
|---|---|---|---|
| Aider | Terminal AI pair-programming, Git integration | Apache-2.0 LICENSE.txt | Study UX/test loop; no dependency |
| SWE-agent | Research coding agent | MIT; README says development moved to mini-SWE-agent | Historical reference; inspect successor |
| LangGraph | Low-level stateful workflow/agent orchestration | MIT | Study workflow patterns; no dependency |
| AutoGen | Multi-agent framework | License not fully inspected in this pass; README says archived | Do not adopt archived repo; successor separate due diligence |
| ACP | Editor-client↔coding-agent protocol | Apache-2.0 | Consider protocol adapter, not orchestration/sandbox |

Five lenses: DeleGATE owns domain/policy; reuse concepts (state machines, protocol versions, event normalization, task DAG, artifact validation); tool/MCP execution must be isolated by DeleGATE; framework benchmarks do not replace controlled task suite; popularity does not prove maintenance/scope/security.

Recommendations: study ACP/LangGraph patterns and Aider UX; inspect mini-SWE-agent separately; do not adopt archived AutoGen. No third-party code transplanted.

Sources: https://github.com/Aider-AI/aider ; https://github.com/SWE-agent/SWE-agent ; https://github.com/SWE-agent/mini-SWE-agent ; https://github.com/langchain-ai/langgraph ; https://github.com/microsoft/autogen ; https://github.com/microsoft/agent-framework ; https://github.com/agentclientprotocol/agent-client-protocol

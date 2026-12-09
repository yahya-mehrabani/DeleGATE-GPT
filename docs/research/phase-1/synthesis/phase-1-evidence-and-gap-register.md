# Phase 1 — Evidence and gap register

| ID | Claim | Evidence | Basis / next validation |
|---|---|---|---|
| E-001 | Baseline tree has README and LICENSE only | Verified, repository snapshot | Recursive tree at baseline SHA |
| E-002 | Project license Apache-2.0 | Verified, source file | LICENSE |
| E-003 | Claude Agent SDK supports library and subprocess use; API key required for third-party agent products unless approved | Verified, official docs | https://code.claude.com/docs/en/agent-sdk/overview; review commercial terms |
| E-004 | Codex exec supports noninteractive JSONL; default sandbox read-only | Verified, official docs | https://learn.chatgpt.com/docs/non-interactive-mode |
| E-005 | Codex sandbox enforcement differs by OS and MCP is separate surface | Verified, official docs | https://learn.chatgpt.com/docs/sandboxing ; https://learn.chatgpt.com/docs/permissions |
| E-006 | Codespaces environment configured by devcontainer | Verified, official docs | https://docs.github.com/en/codespaces/setting-up-your-project-for-codespaces |
| E-007 | Docker Rootless uses user namespaces when prerequisites met | Verified, official docs | https://docs.docker.com/engine/security/rootless/; test target host |
| E-008 | Docker seccomp default blocks ~44 syscalls, moderately protective | Verified, official docs | https://docs.docker.com/engine/security/seccomp/ |
| E-009 | ACP standardizes editor-client↔coding-agent communication | Verified, upstream repo | https://github.com/agentclientprotocol/agent-client-protocol |
| E-010 | Aider license Apache-2.0 | Verified, LICENSE.txt | https://github.com/Aider-AI/aider |
| E-011 | SWE-agent recommends mini-SWE-agent | Declared, README | https://github.com/SWE-agent/SWE-agent |
| E-012 | LangGraph is low-level stateful workflow/agent framework | Declared, README | https://github.com/langchain-ai/langgraph |
| E-013 | AutoGen repository archived | Declared, README | https://github.com/microsoft/autogen |
| E-014 | Installed CLI versions | Unknown | Inspect target host |
| E-015 | Codespaces host isolation suitable for untrusted workers | Unknown | Threat-model/adversarial tests |
| E-016 | Provider terms permit unattended subscription CLI automation | Unknown | Official terms review |
| E-017 | Any agent superior in task quality | Unknown | Controlled Phase 6 benchmark |

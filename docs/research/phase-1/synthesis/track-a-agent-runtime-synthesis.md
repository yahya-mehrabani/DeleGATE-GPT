# Track A — Agent and runtime ecosystem synthesis

**2026-12-09; documentary research only; no target CLI executed.**

Headless/structured output is an adapter capability, not a security boundary. Keep vendor invocation/parsing inside adapters and policy outside worker/model control.

| Candidate | Documentary observation | Evidence / implication |
|---|---|---|
| Claude Agent SDK | Python/TS library or CLI subprocess; permissions, hooks, sessions, subagents and MCP; API-key authentication expected for third-party products unless approved otherwise | Declared; adapter candidate, but authentication/Commercial Terms are gates |
| Codex CLI | `codex exec` for automation; `--json` emits JSONL; default read-only; workspace-write can edit; danger-full-access removes sandbox boundaries | Declared; promising protocol, target OS sandbox must be verified |
| Codex project MCP | Project MCP can execute outside Codex sandbox; trusted-project config can be loaded | Declared; disable/unreview MCP separately |
| ACP | Editor-client↔coding-agent protocol with versioned schema | Verified/documentary; candidate protocol, not sandbox/orchestrator |
| Docker Rootless | Daemon/containers in user namespaces when prerequisites met | Verified/documentary; building block only |
| Docker seccomp | Default profile blocks around 44 of 300+ syscalls; moderately protective | Verified/documentary; defense-in-depth |
| Antigravity CLI | Not verified | Unknown; no support claim |

Five lenses: architecture separates agent/model/runtime/workspace/isolation; implementation bounds streams and handles cancellation/cleanup/schema errors; security forbids host bypass and requires isolation verification; evaluation separates operational smoke from task quality; systems fingerprints versions/config/quotas/session semantics.

Codex platform notes: macOS Seatbelt; Linux/WSL bubblewrap + seccomp; Windows process isolation and legacy fallback modes differ. Network proxy applies to sandboxed command traffic, not all MCP/browser/connector/service surfaces. Claude SDK has policy hooks and permissions but does not replace DeleGATE's host-level controls.

Validation: inspect installed versions/help; verify event schema; test same-agent concurrency and permission denial; test FS/network/process/credential canaries in enforced disposable isolation; review provider automation terms.

Sources: https://code.claude.com/docs/en/agent-sdk/overview ; https://learn.chatgpt.com/docs/non-interactive-mode ; https://learn.chatgpt.com/docs/sandboxing ; https://learn.chatgpt.com/docs/permissions ; https://github.com/agentclientprotocol/agent-client-protocol ; https://docs.docker.com/engine/security/rootless/ ; https://docs.docker.com/engine/security/seccomp/

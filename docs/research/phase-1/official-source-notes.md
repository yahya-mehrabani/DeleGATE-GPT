# Official-source notes — agent runtimes and isolation

**Checked:** 2026-12-09. Documentary findings only; no target binaries or host runtime were executed.

## Claude Agent SDK / Claude Code
The official Agent SDK can run the Claude Code agent loop as a Python/TypeScript library; for other languages the docs describe running the CLI as a subprocess with `-p` and `--output-format json`. SDK capabilities include tools, hooks, subagents, MCP, permissions, sessions and plugins. Anthropic says third-party developers may not offer claude.ai login or rate limits for their products (including SDK-powered agents) unless previously approved; use API-key authentication. Commercial terms govern SDK use.

**Implication:** Claude is a candidate adapter, but auth and product terms are gating requirements. Built-in permissions do not replace DeleGATE's outer execution policy.

Source: https://code.claude.com/docs/en/agent-sdk/overview

## OpenAI Codex CLI
Official docs describe `codex exec` for scripts/CI. Progress is streamed to stderr; final message goes to stdout. `--json` emits JSONL lifecycle/item events. Default `codex exec` sandbox is read-only; `--sandbox workspace-write` permits workspace edits; `danger-full-access` removes filesystem/network sandbox boundaries and is restricted to controlled isolated environments. Docs also warn that project-defined MCP servers can run commands outside the sandbox. Codex local config/MCP is loaded only for trusted projects.

The permission docs describe platform-dependent enforcement: macOS Seatbelt; Linux/WSL bubblewrap and seccomp; Windows process isolation, with fallback modes having different strengths. If required sandbox operations cannot be enforced, some policies are refused. Network proxy rules cover sandboxed command traffic, not every separate surface (MCP, browser, connectors, service traffic).

**Implication:** codex exec JSONL is a useful adapter protocol, but DeleGATE must parse all terminal events, apply its own policy, disable/unreview project MCP, and validate sandbox behavior on the target OS. Do not select full access.

Sources:
- https://learn.chatgpt.com/docs/non-interactive-mode
- https://learn.chatgpt.com/docs/sandboxing
- https://learn.chatgpt.com/docs/permissions
- https://github.com/openai/codex

## Docker Rootless and seccomp
Docker Rootless runs daemon and containers inside a user namespace without root privileges, subject to prerequisites including newuidmap/newgidmap and subordinate UID/GID ranges. Docker docs recommend confirming the active Rootless context with `docker info`. Docker's default seccomp profile is an allowlist that blocks around 44 syscalls out of 300+, described as moderately protective with broad compatibility.

**Implication:** Rootless + seccomp are potential defense-in-depth layers, not a proof of containment. Need separate tests for mounts, credentials, networking, process tree, cgroups/resources, nested containers, daemon socket exposure and host kernel.

Sources:
- https://docs.docker.com/engine/security/rootless/
- https://docs.docker.com/engine/security/seccomp/

## Gate implications
- No real worker until the exact platform's enforcement mode is verified.
- Keep MCP/plugins/hooks disabled unless individually reviewed and contained.
- Store only auth references; never copy auth files or token values into workers.
- Record requested and observed sandbox/approval mode as separate evidence.
- A docs claim is Declared/Verified-documentary, not operationally Verified for DeleGATE.

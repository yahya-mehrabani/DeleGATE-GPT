# Track A — Agent and runtime ecosystem synthesis

**2026-12-09; partial documentary research; no target CLI executed.**

Headless/structured output is an adapter capability, not a security boundary. Keep vendor invocation/parsing inside adapters and policy outside worker/model control.

| Candidate | Observation | Evidence / implication |
|---|---|---|
| Claude Code | Official docs describe programmatic/non-interactive use and structured output | Declared/documentary; adapter candidate, test installed version |
| Codex CLI | Canonical project exposes exec and machine-readable event output; sandbox/approval separate | Declared/documentary; normalize events, don't conflate JSON with sandbox |
| ACP | Editor-client↔coding-agent protocol with versioned schema | Verified/documentary; protocol candidate, not sandbox/orchestrator |
| Docker Rootless | Daemon/containers in user namespaces when prerequisites met | Verified/documentary; building block only |
| Docker seccomp | Kernel syscall filtering with compatibility trade-offs | Verified/documentary; defense-in-depth |
| Antigravity CLI | Not verified | Unknown; no support claim |

Five lenses: architecture separates agent/model/runtime/workspace/isolation; implementation bounds streams and handles cancellation/cleanup/schema errors; security forbids host bypass and requires isolation verification; evaluation separates operational smoke from task quality; systems fingerprints versions/config/quotas/session semantics.

Validation: inspect installed versions/help; verify event schema; test same-agent concurrency and permission denial; test FS/network/process/credential canaries in enforced disposable isolation; review automation terms.

Sources: https://docs.anthropic.com/en/docs/claude-code ; https://github.com/openai/codex ; https://github.com/agentclientprotocol/agent-client-protocol ; https://docs.docker.com/engine/security/rootless/ ; https://docs.docker.com/engine/security/seccomp/

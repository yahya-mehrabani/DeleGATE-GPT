# Proposed threat model

**Status:** initial proposal; requires target-host review.

Assets: host filesystem/repos, credentials/tokens, provider accounts, runtime configuration, worker workspaces/artifacts, evidence/benchmark/audit data, quotas/spend.

Trust boundaries: user→API; policy→selector; orchestrator→runtime; runtime→isolation; envelope→worker process tree; worker artifacts→validation/human; app→provider/network.

| Threat | Required control | State |
|---|---|---|
| Prompt injection/poisoned repo | Treat content as untrusted; policy outside model | Design only |
| False completion | Objective validation and terminal adjudication | Model contract only |
| Host filesystem | Mount allowlist, canonical paths, symlink checks | Not implemented |
| Credential inheritance | Env allowlist; no home/socket mounts; synthetic canaries | Not implemented |
| Network exfiltration | Deny by default; narrow egress/canary | Not implemented |
| Process escape/orphans | Process-tree supervisor, limits, teardown | Not implemented |
| Sandbox fallback | Verify before launch; fail closed | Real dispatch denied |
| Cross-worker contamination | Separate workspace/state/temp dirs | Not implemented |
| Extensions/MCP/hooks | Disable by default; review/contain | Not implemented |
| Quota exhaustion | Admission control and budget ceilings | Not implemented |
| Evidence staleness | Provenance, fingerprints, expiry | Partial types only |

Invariants: no real unattended dispatch without current configuration-bound verified isolation; missing evidence never grants permission; workers cannot change policy; no broad credential/home/container socket mounts; bounded fan-out/output/time/spend; failed canary blocks config; no secret values or secret-derived hashes in evidence. No host or isolation backend tested; not a security certification.

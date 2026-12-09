# ADR 0002: Mock-only until isolation is verified

- Status: Proposed safety default
- Date: 2026-12-09

No target OS/kernel/runtime or isolation provider could be inspected or tested. Allow deterministic no-op mock only. Deny real worker dispatch even if caller-supplied metadata claims isolation. Enable a real runtime only after a provider is implemented, configuration-bound evidence is fresh, and threat-model acceptance tests pass. This intentionally means the prototype cannot yet run coding agents.

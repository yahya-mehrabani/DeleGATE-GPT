# DeleGATE

**Discover · Evaluate · Leverage · Execute**

A capability-driven, policy-first system for coordinating coding agents. This repository now contains an early Python reference prototype and research/design artifacts, not a production-ready orchestrator.

## Current safety boundary

- The deterministic mock worker is the only permitted execution path.
- Real-agent dispatch is deliberately denied, including when a caller supplies isolation evidence. A concrete runtime adapter, isolation provider, and independently verified host configuration do not yet exist.
- Workspace separation is not a security sandbox.
- Unknown capabilities remain unknown; declared capabilities are not treated as verified.
- Worker output is untrusted and a zero exit code alone is not proof of task success.

## Development

Requires Python 3.11+.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

The project uses only the Python standard library at runtime. Pytest is a development dependency.

## Quick start

```bash
delegate mock-run --task-id demo --worker-id mock-1 --objective "demonstrate the safe mock path"
delegate policy-check --task-id demo --worker-id worker-1 --fingerprint local-config
```

The second command is expected to be denied because no verified isolation evidence or real runtime is available.

## Status

See `docs/execution/task-ledger.md`, `docs/architecture/overview.md`, and `docs/release/phase-8-release-readiness.md`. No real coding agent, isolation backend, operating system, or kernel is currently marked as operationally supported.

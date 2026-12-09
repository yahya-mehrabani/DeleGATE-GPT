# Phase 3 — Execution baseline

**Status: BLOCKED for real execution; mock-only prototype available.**

Implemented: Python package/CLI; evidence/context/decision/event/outcome types; deterministic fail-closed policy; no-op mock worker; capability evidence seed; mock DAG; 20 unit tests; CI matrix Python 3.11–3.13.

Local verification: `PYTHONPATH=src python -m pytest -q tests` — **20 passed** in assistant isolated Python 3.13 environment. CLI smoke: mock-run emits valid JSON/exit 0; real policy-check exits 2 with `ISOLATION_UNVERIFIED`. Nested event JSON serialization bug fixed with regression test.

Hosted CI: run 48250642882 passed Python 3.11, 3.12 and 3.13.

Not implemented: real process supervisor, PTY, cancellation/process-tree cleanup, workspace manager, isolation provider/canaries, real agent adapters, concurrency, crash recovery.

**Gate 3 BLOCKED.** Mock success is not proof of safe execution.

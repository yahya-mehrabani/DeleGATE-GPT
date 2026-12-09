# Phase 3 — Execution baseline

**Status: BLOCKED for real execution; mock-only prototype available.**

Implemented: Python package/CLI; evidence/context/decision/event/outcome types; deterministic fail-closed policy; no-op mock worker; nine tests; CI matrix Python 3.11–3.13.

Local verification: `PYTHONPATH=src python -m pytest -q tests` — **9 passed** in assistant isolated Python 3.13 environment. CLI smoke test: mock-run emits valid JSON and exits 0; real policy-check exits 2 with `ISOLATION_UNVERIFIED`. A bug in recursive tuple serialization was found and fixed; regression test added.

Hosted CI: run 48250537088 completed successfully; all three matrix jobs (3.11, 3.12, 3.13) passed editable install and pytest.

Not implemented: real process supervisor, PTY, cancellation/process-tree cleanup, workspace manager, isolation provider/canaries, real agent adapters, concurrency, crash recovery.

**Gate 3 BLOCKED.** Mock success is not proof of safe execution.

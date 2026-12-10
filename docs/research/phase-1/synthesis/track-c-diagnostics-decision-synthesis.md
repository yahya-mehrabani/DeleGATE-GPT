# Track C — Diagnostics, evaluation and decision models

**2026-12-09; methodology proposal; no real-agent benchmark trials.**

Operational eligibility precedes task-quality ranking. Headless CLI may still have unsafe permission semantics; smoke tests do not establish code quality.

Evidence record: subject/config fingerprint, capability dimension, evidence level (Verified/Observed/Declared/Inferred/Unknown/Contradicted), scope, source/procedure, environment, tool version, timestamp, result, limitations, expiry and invalidation dimensions. Never include secret values or secret-derived hashes.

Operational diagnostics: executable/version/help; headless JSON/JSONL schema; malformed events; sessions/resume/fork; same-agent concurrency; requested/observed model and effort; permission denial; filesystem/network/process/credential canaries; timeout/cancel/reap; extension/MCP containment; platform/quota metadata. Security probes only inside enforced disposable isolation.

Task-quality evaluation: versioned suites for implementation, debugging, test generation, review, architecture, refactoring, docs and research. Fixed inputs, hidden tests/seeded defects, repeated trials, objective tests before subjective judging, blind comparison, cross-family judges, calibration, preserved failures and uncertainty. Report correctness, regressions, reliability, latency distributions, cost per success and resource usage. Avoid universal rankings.

Selection: compare manual pinning, deterministic rules and optional model selector (default off). Selectors rank only eligible candidates and cannot change permission, isolation, credentials, user pins or policy. Consider model selector only after held-out results beat deterministic baselines. No benchmark data exists; no ranking justified.

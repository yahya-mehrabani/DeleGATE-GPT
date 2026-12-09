# Phase 4 — Diagnostics and capability profiles

**Status: PARTIAL; not operational discovery.**

Implemented:
- Canonical SHA-256 configuration fingerprint with secret-like field rejection.
- In-memory evidence registry with provenance, evidence level, observed/expiry times and limitations.
- Configuration-scoped invalidation.
- Verified evidence lookup rejects expired records and does not promote Declared/Observed evidence.

Not implemented: executable discovery, diagnostic runner, profile persistence, environment/version probes, automated evidence refresh, contradictory evidence resolution, or OS/security probes. The registry is in-memory and is not a security authority; dispatch policy still denies real workers.

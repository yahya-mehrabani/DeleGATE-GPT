# PEBC canonical schemas — 0.1.0-draft

- `pebc.schema.json`: JSON Schema Draft 2020-12; validate known messages against named `$defs`.
- `test-vectors.json`: language-neutral positive/negative vectors.
- CI runs independent Python jsonschema and Ajv 2020-12 validators.

## Draft conventions
- Timestamps: RFC 3339 UTC ending in `Z`; ordering, expiry and clock skew are semantic checks.
- CPU: milli-vCPU (1000 = 1 vCPU); memory/disk/artifact/network transfer: bytes; PID count: integer; wall time: seconds from broker-confirmed start.
- Optional GPU: whole allocation units; bandwidth: bytes/second; cost: integer microunits plus ISO 4217 currency.
- Network: exact lowercase IDNA2008 A-label hostname or one canonical IP literal; no wildcard, suffix matching or CIDR. The schema represents TCP/UDP transport and optional HTTP/HTTPS application protocol, but the v0.1.0 baseline admission policy rejects UDP unless a separately reviewed protocol profile is approved. Worker egress requires an external default-deny network boundary plus a separately administered application-aware gateway. The gateway owns A/AAAA/CNAME resolution, validates every terminal address against versioned IANA IPv4/IPv6 special-purpose registries and deployment deny routes, pins each connection to a validated IP, and revalidates every redirect/retry. Direct worker DNS, DoT, UDP, QUIC/HTTP3, ICMP and raw IP are denied by default. See docs/acceptance/pebc-v0.1.0/network-security-decision.md.
- Credential grants bind a job, audience, scope, expiry, maximum lifetime and opaque revocation reference; no secret values.
- Evidence binds a configuration fingerprint and measured component digests.

## Validation boundary
Schema validates structure/local constraints only. It does not prove policy approval, grant validity/revocation, timestamp ordering, resource enforcement, DNS safety, filesystem path resolution, evidence authenticity, isolation or safe execution. Semantic checks are mandatory. Pin the schema; reject unknown security fields, duplicate keys, malformed UTF-8, NaN/Infinity and excessive payload/depth; enable date-time format assertion; never fetch remote references at runtime.

Proposed offline network policy fixtures are in network-test-vectors.json; they are not executed test evidence. NET-001..NET-016 are specified in the provider conformance suite. No provider or network enforcement has been tested.

Version 0.1.0-draft is not accepted. Changes to permission defaults, lifecycle guarantees, evidence meaning, identity or resource enforcement require renewed review.


## P2A-05 lifecycle draft additions

The draft schema now includes:
- mandatory immutable retry_policy in each Job Spec;
- retry_wait and cancelling Job states;
- attempt_number, lease_generation and last_heartbeat_at status fields;
- attempt-bound lease renewal using renewal_id and requested_duration_seconds (broker computes expiry);
- a heartbeat message for authenticated provider-monitor observations;
- IDEMPOTENCY_CONFLICT as a typed problem code.

Schema validation does not enforce principal binding, lease monotonicity, retry eligibility, heartbeat authenticity or transition legality. Those remain semantic/provider obligations.


## Independent lifecycle review

The lifecycle review is in docs/architecture/lifecycle-independent-review.md. It found CONDITIONAL FAIL / REMEDIATION REQUIRED for baseline fc5cd0c. New lifecycle vectors include broker epoch fencing, provider create idempotency, cancellation/retry races, heartbeat monitor epochs and termination evidence. Current CI checks schema and fixture integrity; it does not execute broker/provider lifecycle behavior.


## P2A-05B executable reference model

The runtime-independent semantic model is in `src/delegate/lifecycle_reference.py`. The 54 lifecycle expected-outcome vectors are executed by `scripts/run-lifecycle-reference-model.py` and covered by `tests/test_lifecycle_reference.py`.

CI PASS means offline deterministic model behavior matches the fixtures. It does not execute provider APIs or prove quorum storage, real provider fencing, cryptographic attestation, cleanup or process termination. P1/P2 conformance remains NOT RUN.

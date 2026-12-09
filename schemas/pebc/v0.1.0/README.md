# PEBC canonical schemas — 0.1.0-draft

- `pebc.schema.json`: JSON Schema Draft 2020-12; validate known messages against named `$defs`.
- `test-vectors.json`: language-neutral positive/negative vectors.
- CI runs independent Python jsonschema and Ajv 2020-12 validators.

## Draft conventions
- Timestamps: RFC 3339 UTC ending in `Z`; ordering, expiry and clock skew are semantic checks.
- CPU: milli-vCPU (1000 = 1 vCPU); memory/disk/artifact/network transfer: bytes; PID count: integer; wall time: seconds from broker-confirmed start.
- Optional GPU: whole allocation units; bandwidth: bytes/second; cost: integer microunits plus ISO 4217 currency.
- Network: exact lowercase IDNA2008 hostname or one IP literal; no wildcard/CIDR. TCP/UDP transport; optional HTTP/HTTPS application protocol. DNS binding, redirect checks and metadata/private/link-local blocking are runtime obligations.
- Credential grants bind a job, audience, scope, expiry, maximum lifetime and opaque revocation reference; no secret values.
- Evidence binds a configuration fingerprint and measured component digests.

## Validation boundary
Schema validates structure/local constraints only. It does not prove policy approval, grant validity/revocation, timestamp ordering, resource enforcement, DNS safety, filesystem path resolution, evidence authenticity, isolation or safe execution. Semantic checks are mandatory. Pin the schema; reject unknown security fields, duplicate keys, malformed UTF-8, NaN/Infinity and excessive payload/depth; enable date-time format assertion; never fetch remote references at runtime.

Version 0.1.0-draft is not accepted. Changes to permission defaults, lifecycle guarantees, evidence meaning, identity or resource enforcement require renewed review.

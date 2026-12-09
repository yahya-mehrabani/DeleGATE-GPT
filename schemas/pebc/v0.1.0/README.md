# PEBC canonical schemas — 0.1.0-draft

This directory contains the canonical JSON Schema for the provider-neutral Execution Broker Contract draft.

## Files
- `pebc.schema.json`: JSON Schema Draft 2020-12. Its root accepts one of the defined PEBC payload shapes; consumers should reference a named definition under `$defs` when validating a known message type.
- `test-vectors.json`: baseline positive and negative validation vectors.

## Canonicalization and digests
For a Job Specification digest, serialize the validated JSON instance using RFC 8785 JSON Canonicalization Scheme (JCS), then calculate SHA-256 over the UTF-8 canonical bytes and encode as `sha256:<lowercase-hex>`. Do not hash pretty-printed JSON, transport framing, or a parsed-and-reserialized object using a non-JCS serializer.

The schema validates structure and local constraints only. It does not prove:
- policy approval or approval freshness;
- credential grant existence, audience, scope or revocation status;
- timestamp ordering or current validity;
- resource enforceability by a provider;
- artifact path safety after filesystem resolution;
- authenticity or truth of evidence;
- isolation or safe execution.

Those are semantic and security gates defined by the contract, conformance suite and threat model. Unknown or unsupported security-critical fields must be rejected; implementations must not silently ignore them.

## Validator requirements
- Use a Draft 2020-12 compliant validator with format assertion enabled for `date-time`.
- Resolve only the pinned schema version; do not fetch remote schema references at runtime.
- Enforce payload size/depth limits before parsing.
- Reject duplicate JSON object keys at the parser boundary.
- Reject NaN and Infinity (not valid JSON numbers).
- Preserve integer precision and treat digests as case-sensitive.
- Validate a concrete message against its named `$defs` target, not merely the root `oneOf`.

## Draft caveats
Version 0.1.0-draft is not yet accepted. The contract still needs review of units, time semantics, network destination normalization, effect vocabulary, credential delivery, and status/error envelope conventions. Any incompatible security-semantic change requires a new schema version.

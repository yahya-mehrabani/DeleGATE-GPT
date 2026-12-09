# RFC 8785 JCS Interoperability Report

- **Status:** NOT STARTED
- **Normative target:** RFC 8785 — JSON Canonicalization Scheme
- **Digest proposal:** SHA-256 over canonical UTF-8 bytes
- **Required independent implementations:** at least two, preferably different language/runtime stacks

## Decision to validate

The current PEBC/ADR proposal is RFC 8785 JCS followed by SHA-256 for the canonical Job Specification digest. This report must establish interoperability, not merely that one library can canonicalize its own output.

## Required implementation record

| Implementation | Language/runtime | Package and exact version | Source/provenance | Maintainer independence reviewed |
|---|---|---|---|---|
| JCS-A | TBD | TBD | TBD | NOT REVIEWED |
| JCS-B | TBD | TBD | TBD | NOT REVIEWED |

## Required vector families

- Object member order permutations.
- Nested objects and arrays; array order must remain significant.
- UTF-8 and Unicode escaping, including supplementary-plane characters.
- String escaping and control characters.
- Number serialization boundaries and IEEE-754 representability rules.
- Negative zero and exponent formatting.
- Invalid/non-I-JSON inputs, duplicate names and non-finite numbers: reject before canonicalization.
- Equivalent input encodings that RFC 8785 defines to canonicalize identically.
- Job Specification envelope binding: identify exactly which fields are included in the digest and which external metadata are excluded.

Use authoritative RFC 8785 vectors plus project-specific PEBC vectors. Record vector source, expected canonical UTF-8 bytes and expected SHA-256 digest.

## Required acceptance procedure

1. Pin both libraries and runtimes.
2. Feed byte-identical valid inputs to both implementations.
3. Compare canonical output bytes exactly, not only parsed JSON equivalence.
4. Compute SHA-256 independently from each implementation's canonical bytes.
5. Require byte-for-byte and digest equality for every valid vector.
6. Require both implementations to reject every invalid vector according to the agreed ingress rules.
7. Run in CI and retain machine-readable outputs and logs.
8. Review canonicalization and digest domain separation/version binding before formal approval.

## Results

| Vector set | Count | JCS-A | JCS-B | Canonical bytes equal | SHA-256 equal |
|---|---:|---|---|---|---|
| RFC 8785 official vectors | TBD | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| PEBC-specific vectors | TBD | NOT RUN | NOT RUN | NOT RUN | NOT RUN |
| Invalid-input rejection vectors | TBD | NOT RUN | NOT RUN | N/A | N/A |

## Open questions

- Confirm the exact canonicalized object boundary (Job Specification only versus a versioned digest envelope).
- Confirm duplicate-key rejection occurs before either JCS library receives parsed objects.
- Confirm all implementations apply the same accepted input domain and number constraints.
- Decide how schema version and digest algorithm identifier are bound to stored evidence.
- Define migration/rotation behavior if the canonicalization profile changes.

## Conclusion

**No interoperability conclusion is currently available.** The JCS proposal remains unverified until two independent implementations pass the same pinned corpus and CI evidence is attached.

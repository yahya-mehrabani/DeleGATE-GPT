# RFC 8785 JCS Interoperability Report

- **Status:** IMPLEMENTED — CI EXECUTION PENDING
- **Normative target:** RFC 8785 — JSON Canonicalization Scheme
- **Digest proposal:** SHA-256 over canonical UTF-8 bytes
- **Implementations selected:** Python and JavaScript, separate packages and runtimes

## Implementation selection

| Implementation | Language/runtime | Package | Version pin | Provenance |
|---|---|---|---|---|
| JCS-A | Python 3.12 | \`rfc8785\` | 0.1.4 | Trail of Bits-maintained Python implementation |
| JCS-B | JavaScript / Node.js 22 | \`canonicalize\` | 2.1.0 | JavaScript implementation listed by RFC 8785 Appendix G |

The packages are distinct implementations in different language/runtime stacks. The fact that both implement the same RFC does not itself prove organizational independence; package provenance and code histories are recorded separately. RFC 8785 Appendix G explicitly lists the JavaScript \`canonicalize\` package and a Python implementation. The selected Python package is the separate \`rfc8785\` distribution; it is not the Appendix G Python port.

## Vector corpus

Machine-readable corpus: \`schemas/pebc/v0.1.0/jcs-vectors.json\`.

| Set | Count | Coverage |
|---|---:|---|
| RFC 8785 Section 3.2.2/3.2.3 | 1 | Primitive serialization, escaping, recursive key sorting, UTF-8 |
| RFC 8785 Section 3.2.3 | 1 | UTF-16 property ordering with control, BMP and supplementary characters |
| RFC 8785 Appendix B | 1 | Number boundaries, exponent formatting, subnormals, negative zero and rounding |
| PEBC-specific | 6 | Job envelope ordering, nested objects, array order, Unicode preservation, empty/null values, property-order permutations |
| **Total** | **9** | |

RFC vectors are transcribed from the published RFC examples and Appendix B. PEBC vectors are project-authored and explicitly labelled in the corpus. Expected canonical strings are golden outputs; their UTF-8 bytes are compared directly and SHA-256 is calculated over those exact bytes.

## Procedure

1. Pin Python package \`rfc8785==0.1.4\`, Node.js major version 22 and npm package \`canonicalize@2.1.0\`.
2. Decode every input using the existing strict PEBC ingress parser before Python canonicalization. The Node runner receives the same raw JSON text and parses it with JavaScript's JSON parser.
3. Compare each implementation's canonical UTF-8 byte sequence against the golden canonical string.
4. Compare Python and Node canonical bytes by Base64 representation and exact hex output.
5. Calculate SHA-256 independently in Python (\`hashlib\`) and Node.js (\`node:crypto\`).
6. Require golden-byte equality, cross-implementation byte equality and digest equality for every vector.
7. Emit a machine-readable report with versions, runtime, provenance, canonical bytes and both digests; upload it as a CI artifact.

Strict ingress rejection (duplicate names, malformed UTF-8, non-finite numbers, unpaired surrogates and parser limits) remains covered by the P2A-02 strict parser suite. The JCS libraries operate only after the accepted JSON input-domain gate. This avoids treating a library's parser behavior as the PEBC ingress policy.

## Digest boundary — still a decision

This task validates canonicalization and hashing primitives only. It does **not** yet approve the PEBC digest envelope. Before formal acceptance, a separate decision must bind:
- the exact object being canonicalized (proposed: immutable Job Specification only);
- PEBC schema/version and canonicalization profile identifier;
- digest algorithm identifier (\`SHA-256\`);
- treatment of provenance, provider-assigned IDs, signatures and mutable lifecycle metadata;
- the immutable point in the lifecycle at which the digest is computed.

Do not hash a loosely defined envelope or include mutable runtime evidence in the Job Specification digest.

## Results

| Vector set | Count | Python | Node.js | Canonical bytes | SHA-256 |
|---|---:|---|---|---|---|
| RFC + PEBC valid vectors | 9 | PENDING CI | PENDING CI | PENDING CI | PENDING CI |
| Invalid ingress vectors | Covered by strict parser tests | PASS in P2A-02 CI | Not a JCS-library responsibility | N/A | N/A |

**Current conclusion:** implementation and corpus are prepared; interoperability is not yet claimed. The task becomes PASSED only after the pinned CI job succeeds and its artifact/logs are inspected.

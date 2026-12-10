# RFC 8785 JCS Interoperability Report

- **Status:** PASS — cross-implementation interoperability verified for the pinned vector corpus
- **Normative target:** RFC 8785 — JSON Canonicalization Scheme
- **Digest algorithm:** SHA-256 over canonical UTF-8 bytes
- **Source commit:** 11a7e8e6c2a70b9f6baf6fc610475d4cfab9db63
- **CI run:** https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065

## Implementation selection

| Implementation | Language/runtime | Package | Version | Provenance |
|---|---|---|---|---|
| JCS-A | Python 3.12.16 | rfc8785 | 0.1.4 | Trail of Bits; PyPI owner and source repository verified |
| JCS-B | JavaScript / Node.js 22.23.5 | canonicalize | 2.1.0 | JavaScript implementation listed in RFC 8785 Appendix G; package maintained separately |

These are separate packages in different language/runtime stacks. The maintainers and repositories are distinct. The Python implementation notes that some parts are adapted from Andrew Rundgren's reference implementation, so this is evidence of cross-implementation interoperability, not a formal source-code lineage audit or proof that no algorithmic ancestry is shared. RFC 8785 Appendix G lists the JavaScript canonicalize implementation and a Python implementation; the selected Python distribution is Trail of Bits' rfc8785 package.

## Vector corpus

Machine-readable corpus: schemas/pebc/v0.1.0/jcs-vectors.json.

| Set | Count | Coverage |
|---|---:|---|
| RFC 8785 Sections 3.2.2/3.2.3 | 1 | Primitive serialization, escaping, recursive key sorting and UTF-8 |
| RFC 8785 Section 3.2.3 | 1 | UTF-16 property ordering with control, BMP and supplementary characters |
| RFC 8785 Appendix B | 1 | Number boundaries, exponent formatting, subnormals, negative zero and rounding |
| PEBC-specific | 6 | Job envelope ordering, nested objects, array order, Unicode preservation, empty/null values and property-order permutations |
| **Total** | **9** | |

RFC vectors are transcribed from the published RFC examples and Appendix B. PEBC vectors are project-authored and explicitly labelled in the corpus. Every valid vector has a golden canonical string.

## Procedure and outcome

1. Pin Python package rfc8785==0.1.4, Node.js 22 and npm package canonicalize@2.1.0.
2. Validate every raw vector with the existing strict PEBC ingress parser before canonicalization.
3. Canonicalize in Python and JavaScript independently.
4. Compare each output against the golden canonical UTF-8 bytes.
5. Compare the two implementation outputs byte-for-byte (Base64 and hex).
6. Compute SHA-256 independently using Python hashlib and Node.js node:crypto.
7. Require all golden-byte, cross-byte and digest comparisons to match.
8. Upload machine-readable evidence to the CI run.

**Result: PASS — 9/9 vectors.** Both implementations produced byte-identical canonical UTF-8 outputs and identical SHA-256 digests for every vector. The full workflow completed successfully: all six jobs passed, including 51 unit tests on each of Python 3.11, 3.12 and 3.13, both schema validators, and the JCS interoperability job.

### Per-vector SHA-256

| Vector | Canonical byte length | SHA-256 |
|---|---:|---|
| RFC8785-3.2.2-primitive-serialization | 118 | 2d5e01a318d0f0879ab568c4be289c8b1f64ef8921a53c6277d5e069978baacb |
| RFC8785-3.2.3-unicode-property-sort | 180 | 5e321556d22018a9656991a9e94f77ec175fa193e52a2429d312f8419ec8b08c |
| RFC8785-appendix-B-number-boundaries | 354 | 8851fb8f4cbe8f11cc5150d439a2ee01b3d02c2e20d33764535222fa1eb37bf2 |
| PEBC-job-spec-order-and-nesting | 415 | 31d44fee366183e911f722bbeed68711b6fa65fc4562057b40297676d94a1a47 |
| PEBC-array-order-is-significant | 65 | a44e66e1ba30d49cf7ad60ac3ac8380daf078587b0320abc1bbc8832c66805d4 |
| PEBC-unicode-preservation-no-normalization | 109 | 831d05e29d853a4df448216dda9f759339db6c89f13a7d1614d70037302803e4 |
| PEBC-empty-and-null-values | 78 | dde9c1c7e7aa1ae858b49afe1c49523640b9e7d0e19f8dbe16df50328af4decf |
| PEBC-member-order-permutation-A | 45 | a8b735c0f9637fd9caf972f30972d227f86d4e733aecd75bfbef6d09f54ab644 |
| PEBC-member-order-permutation-B | 45 | a8b735c0f9637fd9caf972f30972d227f86d4e733aecd75bfbef6d09f54ab644 |

The two PEBC member-order permutations intentionally produce the same canonical bytes and digest.

## Retained evidence

- CI run: https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065
- Evidence artifact: https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48277936065/artifacts/16270985824
- Artifact name: pebc-jcs-interoperability-evidence
- Artifact ID: 16270985824
- Artifact ZIP SHA-256: ae732b3d2e6c0ce44f76f219ec4b51acdbe5fc0857c29ab4ecd96dde827c7a69
- Retention expiry shown by GitHub: 2027-03-09

The artifact contains cross-implementation-results.json and summary.md. The JSON report records implementation versions, runtime, vector provenance, canonical bytes in hex/Base64 and both digest values.

## Invalid-input boundary

Duplicate property names, malformed UTF-8, non-finite numeric constants, numeric overflow, unpaired surrogates and parser resource ceilings are rejected by the strict ingress parser before canonicalization. These cases are covered by the P2A-02 parser tests. The JCS libraries are not relied upon as PEBC ingress validators; duplicate-key rejection must occur before an ordinary object model can collapse duplicate names.

## Digest boundary — still OPEN

P2A-03 validates the canonicalization and hashing primitives only. It does **not** approve the PEBC digest envelope. Before formal acceptance, a separate decision must bind:
- the exact object being canonicalized (proposed: immutable Job Specification only);
- PEBC schema/version and canonicalization profile identifier;
- digest algorithm identifier (SHA-256);
- treatment of provenance, provider-assigned IDs, signatures and mutable lifecycle metadata;
- the immutable point in the lifecycle at which the digest is computed.

Do not hash a loosely defined envelope or include mutable runtime evidence in the Job Specification digest.

## Conclusion

**P2A-03: PASSED.** Cross-implementation JCS interoperability is demonstrated for the pinned 9-vector corpus. The result does not complete Phase 2A: digest-envelope semantics, network security decision, lifecycle semantics, named risk owners/due dates, topology-specific threat review and formal approvals remain outstanding.

# Cross-Artifact Review & Validation — PEBC 0.1.0-draft

- **Status:** In progress; not an acceptance record.
- **Baseline:** 79c53186b28b1b645daa1f2554e529d81dbe6dbd
- **Safety:** P0-only validation. No provider, container, VM, worker, agent, canary or hostile workload.

## Findings and corrections

| ID | Initial inconsistency | Correction in this revision | Remaining limitation |
|---|---|---|---|
| XAR-01 | API had get_job/close_job but schema omitted requests | Added get_job_request and close_job_request to root union | Transport/auth envelope remains open |
| XAR-02 | Credential grant lacked job binding, max lifetime and revocation reference | Made subject_job_id, max_lifetime_seconds and revocation_ref mandatory | Grant authenticity/delivery/revocation are semantic |
| XAR-03 | HTTPS mixed transport and application protocol | TCP/UDP transport; optional HTTP/HTTPS application protocol; exact host/IP model documented | DNS rebinding/redirect/IP enforcement require runtime evidence |
| XAR-04 | Resource units ambiguous | Defined milli-vCPU, bytes, seconds, whole GPU units, bytes/s and ISO-currency microunits | Provider enforcement mapping still unproven |
| XAR-05 | Timestamp timezone unclear | Draft requires RFC3339 UTC Z; added negative vector for offset | Expiry/order/clock skew are semantic |
| XAR-06 | Evidence lacked mandatory fingerprint/measurements | Both fields now required | Trust roots/signatures/independent collection unresolved |
| XAR-07 | Schema prohibited jobs with no artifacts | Empty allowed_paths and zero file/byte limits representable | Filesystem path safety remains runtime work |
| XAR-08 | Conformance omitted AuthN/AuthZ, pre-start, effect immutability and independent verifier | Added AUTH/AUTHZ/READY/EFF/VER tests and traceability matrix | No provider tests executed |
| XAR-09 | Critical/high risks lacked accountable ownership | Added role-based owner, treatment and status | Named individuals, due dates and formal risk acceptance remain unassigned |

## Dual-validator automation

CI now has independent jobs using Python jsonschema Draft202012Validator with FormatChecker and Ajv 8 Draft 2020-12 with ajv-formats. Both consume the same vectors and validate each named $defs target. A workflow is not passed while queued/in progress. These checks do not prove parser hardening, JCS digest correctness or provider behavior.

## Remaining acceptance blockers

1. Both validator jobs must complete green; inspect and fix any divergence.
2. Add semantic duplicate-key, malformed UTF-8, NaN/Infinity, payload/depth-limit and RFC 8785 JCS tests.
3. Review DNS normalization/resolution pinning, redirects, metadata/private address policy and IPv6.
4. Review lease, retry, attempt identity, state transition and termination semantics.
5. Decide transport/authentication and principal binding for idempotency.
6. Assign named individuals and due dates to Critical/High risks; obtain Project Owner/Security Lead review.
7. Select actual broker/provider deployment topology before claiming provider-specific threat-model completeness.
8. Record explicit approval; no implied acceptance.

Python interfaces remain not started. Real dispatch remains denied; mock-only remains the sole permitted execution mode.

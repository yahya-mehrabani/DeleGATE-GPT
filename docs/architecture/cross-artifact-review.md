# Cross-Artifact Review & Validation — PEBC 0.1.0-draft

- **Status:** In progress; not an acceptance record.
- **Baseline:** 79c53186b28b1b645daa1f2554e529d81dbe6dbd
- **Safety:** P0-only validation. No provider, container, VM, worker, agent, canary or hostile workload.

## Findings and corrections

| ID | Initial inconsistency | Correction in this revision | Remaining limitation |
|---|---|---|---|
| XAR-01 | API had get_job/close_job but schema omitted requests | Added get_job_request and close_job_request to root union | Transport/auth envelope remains open |
| XAR-02 | Credential grant lacked job binding, max lifetime and revocation reference | Made subject_job_id, max_lifetime_seconds and revocation_ref mandatory | Grant authenticity/delivery/revocation are semantic |
| XAR-03 | HTTPS mixed transport and application protocol | PEBC 0.1.0-draft Schema and Contract are TCP-only; HTTP/HTTPS remain TCP application protocols; exact host/IP model documented | DNS rebinding/redirect/IP enforcement require runtime evidence |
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
3. ADR-0004 independent review and formal approval were confirmed by the repository owner on 2026-12-09; approval metadata transcription remains open. The 26 P0 fixtures are not executed provider tests. Implementation/provider enforcement and topology-specific evidence remain NOT RUN.
4. Review lease, retry, attempt identity, state transition and termination semantics.
5. Decide transport/authentication and principal binding for idempotency.
6. Assign named individuals and due dates to Critical/High risks; obtain Project Owner/Security Lead review.
7. Select actual broker/provider deployment topology before claiming provider-specific threat-model completeness.
8. ADR-0004 approval is reported and recorded in the ADR. Record remaining package-level, digest-pinned approvals; no implied PEBC package acceptance.

Python interfaces remain not started. Real dispatch remains denied; mock-only remains the sole permitted execution mode.


## Phase 2A handoff — controlled acceptance package

A separate **PEBC Security Hardening & Formal Acceptance** phase is now tracked in `docs/execution/pebc-security-hardening-acceptance-plan.md`. Its auditable package is maintained under `docs/acceptance/pebc-v0.1.0/`.

The package records the existing dual-validator outcome as structural baseline evidence only; it does not upgrade the draft contract to accepted status. Parser-hardening and JCS interoperability have passed; P2A-04 has a proposed network decision and 26 unexecuted P0 fixtures. Lifecycle semantics, named risk ownership, topology-specific threat review and formal signatures remain open. No sign-off is pre-populated.

The Phase 2A exit gate is fail-closed. Python interface design remains gated until explicit acceptance. Real dispatch remains denied and mock-only remains the sole permitted execution mode. No runtime, container, VM, Agent, canary or real security test was performed or authorized by creating these documents.


## P2A-05 — Independent Lifecycle Semantics Review

Review record: docs/architecture/lifecycle-independent-review.md.

The review of baseline fc5cd0c found CONDITIONAL FAIL / REMEDIATION REQUIRED:
- Critical: lease authority/fencing across broker partitions and failover; provider create/start idempotency across broker crash windows; retry/cancellation linearization.
- High: authoritative termination evidence predicate; operation request ID/body binding and API/schema signature mismatch; heartbeat monitor epoch/replay handling; status/state transition alignment.
- Medium: retry-policy cross-field constraints.

The current draft defines proposed normative remediation and adds IDE-008, ATT-003, REC-004, LEA-005/006, CAN-006/007, HBT-003/004, TERM-001..003 and STA-004/RET-004. These vectors remain expected outcomes until executed by a deterministic reference model. P1/P2 provider failure-injection remains NOT RUN. The review is a separate document-level pass, not an independent human security approval.


## P2A-05B — executable lifecycle reference model

The offline reference model and runner are committed at `src/delegate/lifecycle_reference.py` and `scripts/run-lifecycle-reference-model.py`. All 54 vectors pass, with focused tests for state-version CAS arbitration, broker epoch/quorum loss, provider-create replay, lease expiry, heartbeat replay, termination evidence and readiness/lease-before-launch.

Final CI evidence: [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998), 8/8 jobs passed, 111 unit tests per Python version. This is model-level evidence only. Independent human re-review and P1/P2 provider testing remain outstanding; P2A-05 and P2A-GATE are not passed.

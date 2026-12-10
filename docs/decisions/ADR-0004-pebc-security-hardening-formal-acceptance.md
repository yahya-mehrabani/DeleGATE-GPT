# ADR-0004: Establish PEBC Security Hardening & Formal Acceptance phase

- **Status:** Proposed; phase scaffold approved for planning, formal PEBC acceptance pending
- **Date:** 2026-12-09
- **Related:** PEBC v0.1.0-draft; ADR-0001; ADR-0002; ADR-0003; Phase 2A

## Context

The initial dual-validator CI confirms that the current JSON Schema accepts/rejects the shared structural vectors consistently in Python jsonschema and Ajv. It does not prove strict JSON parsing, duplicate-key rejection, malformed UTF-8 handling, non-finite number rejection, resource limits, RFC 8785 JCS interoperability, network enforcement, provider topology or isolation.

The cross-artifact review also leaves network and lifecycle semantics, named individual risk owners/due dates, topology-specific threat review and explicit formal approval unresolved. Starting Python interfaces before these issues are settled would encode unaccepted assumptions into implementation.

## Decision

Establish a separate **Phase 2A — PEBC Security Hardening & Formal Acceptance** before Python Interface design.

The phase shall produce a controlled Acceptance Package under `docs/acceptance/pebc-v0.1.0/`, including:
1. Test Results;
2. RFC 8785 JCS Interoperability Report;
3. Network Security Decision;
4. named Critical/High Risk Register;
5. selected Broker/Provider Topology Decision and threat-model review;
6. formal, attributable acceptance record pinned to immutable artifact digests.

The phase is fail-closed. Every mandatory criterion must be supported by actual evidence. Templates, proposals, role-only owners, unexecuted tests and provider self-attestation do not satisfy acceptance.

## Explicit constraints

- Python Interface remains NOT STARTED until P2A-GATE passes and explicit approval is recorded.
- Real dispatch remains DENIED; mock-only remains the sole permitted execution mode.
- This ADR does not authorize a broker/provider runtime, adapter, container, VM, Agent, canary, escape test or hostile workload.
- Offline parser/JCS tests may be developed and executed as ordinary software validation.
- Any provider-facing or isolation test requires separate written scope, disposable target, rollback/termination plan, safety review and explicit authorization.
- Acceptance of PEBC design artifacts is not provider qualification or production readiness.

## Consequences

- Adds an explicit pre-interface phase and auditable evidence package.
- Keeps current structural validator results as limited baseline evidence, not full contract acceptance.
- Requires named owners and due dates rather than role-only accountability.
- Requires the actual topology before threat-model completeness can be claimed.
- Prevents formal acceptance from being inferred from successful CI or documentation completion.

## Acceptance criteria for this ADR

This phase-management ADR may be accepted as a planning decision by the Project Owner. PEBC itself remains unaccepted until every P2A exit criterion is met and the separate formal acceptance record is completed.

# ADR-0003: Define schema, conformance and threat model before broker interfaces

- **Status:** Proposed; awaiting project review and acceptance
- **Date:** 2026-12-09
- **Related:** PEBC 0.1.0-draft; ADR-0001; ADR-0002

## Context

The provider-neutral Execution Broker Contract defines logical behavior but leaves machine validation, interoperable conformance tests and a complete threat model underspecified. Implementing Python interfaces now would freeze assumptions into code before the wire model and security acceptance criteria are reviewable.

## Proposed decision

1. Publish a pinned JSON Schema Draft 2020-12 package for Job Specifications and broker messages.
2. Define RFC 8785 JCS plus SHA-256 as the proposed canonical Job Specification digest construction.
3. Publish language-neutral provider conformance profiles and test catalog, separating offline/schema tests, provider contract/failure tests and separately authorized isolation qualification.
4. Publish an execution threat model with trust domains, attacker capabilities, assets, attack paths, controls and test traceability.
5. Keep all deliverables as drafts until explicit review and acceptance.
6. Only after schema, conformance suite and threat model are accepted, design language-specific interfaces. Python interface work must still not enable real execution.
7. Keep mock-only execution and real dispatch denied until a provider is separately qualified and explicit authorization is granted.

## Alternatives considered

- **Implement Python protocols immediately:** rejected; risks encoding unresolved message and trust semantics.
- **Use provider SDK types as the contract:** rejected; creates provider coupling and leaks substrate details into policy.
- **Schema + language-neutral tests + threat model first:** proposed; supports independent review and multiple future adapter languages.

## Consequences

- Schema validation is distinct from semantic policy/security validation.
- Provider conformance is scoped to an exact provider configuration and threat model.
- Passing API tests does not establish sandbox isolation.
- P3 hostile/isolation tests require separate written authorization and a disposable target.
- No provider, runtime, broker service or worker is implemented by this decision.

## Acceptance criteria

- Contract owners agree on message fields, units, defaults, timestamp rules, canonicalization and compatibility.
- Schema passes all positive/negative vectors using Python jsonschema and Ajv Draft 2020-12 validators in CI.
- Semantic parser-hardening and RFC 8785 JCS tests are implemented and pass.
- Conformance catalog maps each PEBC requirement and threat family to stable IDs and P0/P1/P2/P3 authorization gates.
- Threat model is reviewed against selected deployment topology; every Critical/High risk has a named accountable owner, due date and treatment.
- Contract, schema, suite and threat model have no unresolved contradictions.
- Explicit project approval recorded before Python interface design begins.

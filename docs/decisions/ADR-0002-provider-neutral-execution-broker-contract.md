# ADR-0002: Adopt a provider-neutral execution broker contract

- **Status:** Proposed; awaiting project review and acceptance
- **Date:** 2026-12-09
- **Decision scope:** Logical contract between DeleGATE control plane and execution providers
- **Related:** ADR-0001 (Docker remains unqualified); `docs/architecture/execution-broker-contract.md`

## Context

DeleGATE needs a stable boundary for execution across containers, VMs, microVMs and external execution services. Implementing a Docker-specific runtime before the trust model and lifecycle semantics are specified would couple orchestration to one substrate and risk treating API abstraction as a security boundary.

The current Codespaces evidence shows that the development process has a group-permission path to a Docker Unix socket. A broker in that same trust domain cannot prevent bypass while untrusted code can reach the raw socket. Docker is not qualified for real worker execution in this environment.

## Proposed decision

1. Define a provider-neutral, task-level Execution Broker Contract before implementing any real runtime.
2. Keep deterministic policy, approval, evidence, audit and independent verification in the trusted control plane.
3. Require a broker in a separate trusted domain from untrusted workers.
4. Specify immutable Job Specifications, explicit effects/resource/network/credential envelopes, broker-issued worker identity, lifecycle operations, workspace/artifact boundaries, evidence and typed failure semantics.
5. Require fail-closed provider capability negotiation and evidence-backed conformance. A declaration or API contract test is not isolation proof.
6. Keep the existing deterministic mock as the only permitted execution path until a concrete provider passes separately reviewed qualification gates.
7. Do not expose Docker sockets, generic provider APIs, host paths or provider credentials to workers.

## Alternatives considered

- **Docker-specific runtime now:** rejected; premature coupling and no qualified security boundary.
- **Broker inside current Codespace:** rejected as a security boundary because raw Docker socket access exists in the same trust domain.
- **Provider-neutral contract first:** proposed; separates logical job semantics from substrate and allows independent provider evaluation.
- **External broker plus per-job VM/microVM:** preferred production direction for untrusted workloads, but provider choice and qualification remain open.

## Consequences

- Initial implementation work is documentation/schema/contract-test design only; no real runtime is enabled.
- Provider adapters must map logical requirements to enforceable controls and reject unsupported controls.
- Security evidence is scoped to provider configuration and expires on drift.
- Unknown or stale evidence cannot authorize dispatch.
- The interface must handle ambiguous failures, cancellation races, cleanup failure and bounded retries.
- The contract does not certify any provider or environment.

## Acceptance criteria

- Contract reviewed for threat model, lifecycle, identity, resource/network/credential constraints, workspace/artifacts, evidence and failure handling.
- Canonical schema and compatibility policy agreed.
- Contract test vectors and provider qualification gates defined.
- Broker deployment trust boundary documented.
- Explicit project approval before implementation of a real provider.


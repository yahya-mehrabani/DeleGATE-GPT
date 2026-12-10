# Broker / Provider Topology Decision — PEBC v0.1.0

- **Status:** OPEN — no production topology selected
- **Decision owner:** Project Owner (individual TBD)
- **Security reviewer:** Security Lead (individual TBD)
- **Runtime reviewer:** Runtime Platform Lead (individual TBD)

## 1. Decision required

Select and document the actual deployment topology against which the PEBC threat model, network controls, credential boundaries, evidence sources and provider conformance suite will be evaluated.

A logical diagram is insufficient. The decision must name the provider/service and deployment boundary, administrative ownership, identity model, network paths, storage boundaries and exact configuration to be qualified.

## 2. Mandatory topology components

| Component | Trust domain | Required documentation |
|---|---|---|
| Orchestrator / deterministic policy | Trusted control plane | Deployment, principal, approval authority |
| Execution Broker | Separate trusted service | Admin boundary, API auth, signing/lease keys |
| Provider adapter | Broker-side, least privilege | Runtime identity, permissions, build provenance |
| Provider control plane | Privileged provider domain | API endpoint, credentials, admin ownership |
| Per-job worker environment | Untrusted data plane | Isolation type, lifecycle, identity, image/kernel/runtime |
| Workspace/artifact service | Separate data service | Snapshot immutability, ACL, size limits, retention |
| Credential broker | Separate secret boundary | Grant issuance, audience, expiry, revocation |
| Egress gateway/firewall | Outside worker control | DNS binding, redirect checks, address policy, logs |
| Evidence/audit store | Integrity-protected service | Signatures, timestamps, retention, access control |
| Independent verifier | Outside worker domain | Identity, read-only access, verification policy |

## 3. Candidate patterns to evaluate

These are candidates, not decisions or approvals.

### A. Separately administered execution service with per-job ephemeral VM/microVM
Evaluate strongest separation of broker administration and worker execution, evidence quality, lifecycle APIs, network enforcement, cost and operational complexity.

### B. Broker in a separately administered control plane; provider creates per-job VM/microVM
Evaluate control-plane separation, provider API scope, attestation/measurement availability, cleanup and termination guarantees.

### C. Container execution on a shared provider host
Treat as a higher-risk candidate. Require explicit kernel-sharing analysis, host hardening, no worker-visible daemon socket, independently verified restrictions and an explicit residual-risk decision. A container alone is not presumed to contain a hostile kernel-level attacker.

### D. Current GitHub Codespaces Docker endpoint
**Not qualified and not selected.** The available observations show a Docker socket permission path from the Codespaces process context, namespace separation for the visible daemon, and unresolved daemon placement/host authority. Do not expose this socket to workers or treat an in-Codespace broker as a security boundary.

## 4. Required decision record

- Selected provider/service and plan/tier:
- Selected pattern (A/B/C/other):
- Broker deployment/admin boundary:
- Provider control-plane identity and permissions:
- Worker isolation boundary and per-job lifecycle:
- Worker-to-broker/provider reachability:
- Workspace and artifact data flows:
- Credential issuance and revocation path:
- DNS/egress enforcement location:
- Evidence/attestation sources and trust roots:
- Logging/monitoring and incident response:
- Configuration fingerprint dimensions:
- Data classification and residency:
- Failure/partition/termination/cleanup behavior:
- Cost and operational constraints:
- Rejected alternatives and rationale:
- Residual risks and compensating controls:
- Exact configuration/version to qualify:

## 5. Required topology-specific threat review

Update the threat model with:
- component and trust-boundary diagram;
- data-flow diagram, including credentials and artifacts;
- reachable sockets, APIs, metadata endpoints and identity services;
- administrative separation and break-glass paths;
- worker compromise and provider compromise assumptions;
- DNS/redirect/IPv6 enforcement details;
- resource and lifecycle enforcement evidence;
- provider evidence provenance and limitations;
- incident response and quarantine procedure.

## 6. Decision and approval

No topology is selected by this scaffold. The preferred direction remains a broker outside the worker trust domain and per-job ephemeral VM/microVM or a separately administered execution service, subject to evidence and explicit decision.

- Project Owner: NOT SIGNED
- Security Lead: NOT SIGNED
- Runtime Platform Lead: NOT SIGNED
- Decision date: TBD
- Decision version/digest: TBD

Real dispatch remains denied until the selected topology is separately qualified and explicitly authorized.

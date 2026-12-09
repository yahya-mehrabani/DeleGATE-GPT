# Threat Model — DeleGATE Execution and Provider Boundary

- **Status:** Initial design threat model; proposed, not accepted.
- **Version:** 0.1.0-draft
- **Scope:** DeleGATE control plane, execution broker, provider adapter, worker environment, workspace/artifacts, credentials, evidence and audit.
- **Out of scope:** General compromise of GitHub, model providers or cloud vendors beyond their integration boundary; physical attacks on provider facilities; full supply-chain threat model (tracked separately).
- **Operational state:** No real worker dispatch is authorized. This document does not authorize penetration, escape, canary or destructive testing.

## 1. Security objectives

O1. Only a deterministic policy decision over the exact immutable Job Specification can authorize a job.
O2. Untrusted workers cannot cross into the broker/control plane, another job, host, provider control plane or credential domain.
O3. Provider-enforced resource, time, network and effect constraints cannot be silently weakened.
O4. Workspace inputs remain immutable; outputs are bounded, treated as untrusted and independently verified.
O5. Cancellation, termination, credential revocation and cleanup are observable; uncertainty fails closed.
O6. Evidence is authentic enough for its declared assurance, fresh, scoped to a configuration fingerprint and invalidated on drift.
O7. Audit records support reconstruction without retaining secrets or unnecessary personal data.

## 2. System and trust boundaries

### 2.1 Logical flow

`Requester → Orchestrator → Policy Engine → Execution Broker → Provider Adapter → Disposable Environment → Worker`

Supporting trusted services: Workspace Service, Credential Broker, Evidence Registry/Audit Log and independent Verifier.

### 2.2 Trust domains

- **TD0 — Requester/input:** user task, repository contents, issue text, external prompts. Treat as untrusted; may contain prompt injection or malicious code.
- **TD1 — Trusted control plane:** orchestrator, deterministic policy engine, approval state and verifier. High-integrity domain; no worker-controlled code.
- **TD2 — Broker infrastructure:** broker, provider adapter and their service identities. Trusted but exposed to malformed requests and provider failures; deploy separately from workers.
- **TD3 — Provider control plane:** cloud/VM/container APIs and administrative credentials. Highly privileged; reachable only by broker-side adapter through narrow authorization.
- **TD4 — Worker data plane:** agent, shell, tools, processes and dependencies. Fully untrusted and assumed compromised during a job.
- **TD5 — Data services:** immutable workspace snapshots, artifact store, credential service, evidence/audit store. Each has a separate access policy and service identity.

A network/API abstraction is not a security boundary by itself. A broker colocated with a worker, or a broker that shares a raw Docker socket with worker-reachable processes, does not satisfy TD1/TD2 separation.

## 3. Adversary model

### Capabilities assumed
An attacker may control a task prompt, repository file, dependency, build script, agent tool/plugin, worker process or artifact. They may execute arbitrary code with the worker's granted privileges; exploit parser/protocol edge cases; lie about identity/status; race lifecycle operations; replay requests; attempt lateral movement; exhaust resources; induce network partitions/provider errors; and return malicious filenames, symlinks or content.

The attacker may have a valid low-privilege job and attempt to exceed its scope. The attacker may exploit a compromised or buggy adapter. The model assumes external provider infrastructure may fail or provide incomplete/incorrect observations.

### Not assumed away
- Prompt injection is a control-plane input threat, not solved by model instruction hierarchy.
- Worker self-reports are not trusted evidence.
- Provider capability declarations are not proof.
- A successful API call is not proof of isolation.
- A container boundary is not assumed sufficient against a hostile kernel-level attacker.
- Availability can be degraded; the system prioritizes containment and integrity over completing a job.

### Security assumptions requiring validation
- Cryptographic primitives and key custody are sound.
- TD1/TD2 identities and deployment controls are independently administered.
- Provider isolation claims can be tested and evidence obtained.
- Time sources are sufficiently reliable for expiry/lease decisions.
- Artifact and workspace stores enforce their own authorization boundaries.

If an assumption cannot be evidenced, the dependent capability remains unavailable.

## 4. Assets and security properties

| Asset | Security property | Primary impact if lost |
|---|---|---|
| Policy decisions and approval scope | Integrity, freshness | Unauthorized execution/effects |
| Job Specification and digest | Integrity, immutability | Approval substitution or privilege expansion |
| Broker/provider credentials | Confidentiality, integrity | Infrastructure takeover |
| User/developer/cloud credentials | Confidentiality, scope | Account/repository/cloud compromise |
| Workspace snapshot | Confidentiality, integrity | Data theft or source tampering |
| Other jobs and tenant data | Isolation, confidentiality | Cross-job/tenant compromise |
| Provider environment | Containment, availability | Host/neighbor compromise |
| Resource budget | Availability, cost integrity | DoS or financial abuse |
| Artifacts and manifests | Integrity, provenance | Malicious output or supply-chain compromise |
| Evidence and fingerprints | Authenticity, freshness | False security authorization |
| Audit log | Integrity, confidentiality | Loss of accountability or data leakage |
| Lifecycle/lease state | Integrity, availability | Orphaned worker or false completion |

## 5. Threat analysis and required controls

| ID | Threat / attack path | Assets and impact | Required mitigations | Verification |
|---|---|---|---|---|
| T-01 | Prompt injection in task/repository tricks agent into requesting extra effects or disclosing data | Policy, credentials, workspace | Treat content as data; deterministic effect allowlist; no model authority to grant permissions; independent verifier | POL-001, IDN-001 |
| T-02 | Malicious or compromised worker escapes environment to host/neighbor | Host, other jobs, secrets | Per-job disposable VM/microVM preferred; separate admin domain; minimal identity; hardened boundary; no raw host socket; independently qualified isolation | ISO-001..004 |
| T-03 | Worker reaches Docker/provider socket or control API | Provider credentials, host, other workloads | No socket/API mount or inherited credential; broker-only control plane; deny egress; test effective reachability | ISO-001, ISO-004 |
| T-04 | Broker/adapter confused-deputy accepts broader caller request | Provider, policy, credentials | Authenticate principal; bind approval to canonical spec digest and exact scope; broker revalidates policy; no arbitrary passthrough | IDE-002, POL-001 |
| T-05 | Unknown field, parser differential, duplicate key or schema downgrade bypasses validation | Job spec, policy | Strict schema version pin; reject unknown security fields/duplicate keys; canonicalize before digest; parser limits | SCH-001..003, DIG-001..002 |
| T-06 | Replay/race creates duplicate or unauthorized job | Resources, workspace, credentials | Principal-scoped idempotency; atomic create; unique attempt identity; replay protection | IDE-001..003, REC-001 |
| T-07 | Provider silently weakens CPU/memory/PID/disk/time constraints | Availability, cost | Mandatory hard ceilings; semantic capability mapping; reject unenforceable limits; measure effective controls | CAP-001, RES-001 |
| T-08 | Network policy bypass via DNS rebinding, redirects, alternate protocol, proxy or IPv6 | Workspace, credentials, external systems | Egress proxy/firewall outside worker; destination normalization; resolve and bind policy at connection; deny metadata/private/link-local by default; test redirects and protocols | NET-001..002 |
### T-08 — required control refinement (P2A-04)

Network policy is enforced by two independent layers: an application-aware Egress Gateway and an infrastructure network boundary outside the worker trust domain. The worker receives no direct DNS, arbitrary TCP/UDP, raw IP, host-network or provider-control-plane route. The gateway owns DNS resolution, validates complete A/AAAA/CNAME results, rejects any prohibited address, pins each connection to an exact validated IP and re-evaluates redirects/retries. IANA IPv4/IPv6 registry snapshots and provider-specific metadata/control-plane routes are part of the configuration fingerprint. UDP/QUIC is denied in the baseline. Gateway and network enforcement must be separately administered and independently evidenced.

Traceability: NET-001..NET-016. NET-013 is P3 and requires separate written authorization and disposable infrastructure. No provider has passed these tests. A same-trust-domain proxy, application URL check or successful DNS lookup is not evidence of enforcement.

| T-09 | Credential leaks through env, process args, logs, crash dump, filesystem or artifacts | Credentials/accounts | Short-lived task grants; brokered injection; audience/scope/expiry; no ambient creds; redact logs; revoke on terminal path | CRE-001..002, CLN-001 |
| T-10 | Cross-job access via shared volume, cache, process namespace, artifact ID or broker authorization bug | Other jobs/tenant data | Per-job identity and storage namespace; deny-by-default ACLs; avoid shared writable caches; authorization on every object | ISO-002 |
| T-11 | Workspace mutation or path traversal causes host overwrite | Source, host files | Immutable input snapshot; isolated output area; path normalization; reject traversal, symlink escape, device/socket and hardlink cases | WS-001..002, ART-002 |
| T-12 | Malicious artifact exploits verifier, developer tooling or downstream consumer | Control plane, supply chain | Treat bytes as hostile; size/type limits; no automatic execution/rendering/import; isolated scanning; digest/provenance; human approval for apply | ART-001..002 |
| T-13 | Worker lies about completion, identity, tests or isolation | Evidence, policy, output integrity | Broker-authoritative lifecycle; independent verifier; attestations from trusted source; self-report never sufficient | IDN-001, EVD-002 |
| T-14 | Stale or forged evidence authorizes unsafe provider after drift | Isolation gate | Signed/source-attributed evidence; expiry; fingerprint binding; drift invalidation; independent collection | EVD-001..002 |
| T-15 | Cancellation race or network partition leaves worker running after job is marked done | Credentials, data, cost | Separate cancel-request/termination-confirmed states; reconciliation; lease expiry; quarantine; revoke grants; no false completion | CAN-001..002, REC-001..002 |
| T-16 | Cleanup failure leaves orphan environment or credentials | Host, credentials, availability | Cleanup on every terminal path; retry/reconcile; quarantine; revoke; alert; suspend admission per policy | CLN-001 |
| T-17 | Resource exhaustion or fork/process/file flood | Provider availability, cost | Enforced CPU/memory/PID/disk/time/network caps; bounded logs/artifacts; admission control | RES-001, ART-002 |
| T-18 | Audit/log injection, secret leakage or evidence deletion | Audit, credentials, accountability | Structured append-only records; output escaping; redaction; restricted writers; tamper evidence; bounded retention | AUD-001..002 |
| T-19 | Adapter dependency/build compromise | Broker/provider credentials | Reproducible/pinned builds, dependency review, signed artifacts, minimal privileges, separation of duties and rapid revocation | Supply-chain review (separate plan) |
| T-20 | Provider control-plane compromise or false attestation | All provider-hosted assets | Minimize trust; independent measurements; multi-source evidence; isolate high-value secrets; provider risk acceptance; fail closed on contradiction | Independent qualification |

## 6. Security invariants

1. No worker-controlled principal can call policy approval, broker administration, provider administration or credential issuance APIs.
2. No worker can access a raw host/container daemon socket, host filesystem path, provider control-plane credential or another job's data.
3. A Job Specification is immutable and cryptographically bound to its approval, environment, attempt and evidence.
4. Unknown, stale, contradictory or missing mandatory evidence blocks real dispatch.
5. No resource/network/effect/credential requirement may be silently weakened.
6. Worker output and status are untrusted; independent verification occurs outside TD4.
7. A job is not complete until collection, termination and required cleanup are confirmed.
8. Cancellation uncertainty or cleanup failure triggers quarantine and admission control.
9. Secrets never enter logs, job status, artifact manifests or evidence payloads.
10. Mock mode cannot be represented as proof of real provider isolation.

## 7. Initial risk register

| Risk | Likelihood before controls | Impact | Initial rating | Treatment |
|---|---|---|---|---|
| Worker escape / control-plane reachability | Medium | Critical | Critical | Avoid until provider-specific P3 qualification |
| Raw Docker socket exposure | High in observed Codespaces process context | Critical | Critical | Do not expose socket to workers; separate broker |
| Credential exfiltration | Medium | Critical | High | No ambient credentials; scoped grants |
| Policy/spec substitution | Medium | High | High | Canonical digest + approval binding |
| Artifact-based compromise | High | High | High | Untrusted artifact boundary and independent validation |
| Orphaned jobs / cleanup failure | Medium | High | High | Reconciliation, quarantine, revocation |
| Resource abuse | High | Medium/High | High | Hard limits and admission control |
| False/stale isolation evidence | Medium | Critical | Critical | Independent evidence, expiry and fingerprinting |

Ratings are qualitative and must be revisited with the selected provider, deployment topology, data classification and attacker access.

## 8. Required architecture decisions before real execution

- Broker must be separately administered from worker environment; a same-Codespace broker is not acceptable where workers can reach the Docker socket.
- Production untrusted execution should target per-job ephemeral VM/microVM or a separately administered execution service with independently verified boundary. Container-only isolation requires an explicit threat/risk decision and stronger supporting evidence.
- Network egress is deny-by-default and enforced outside worker control.
- Credential grants are explicit, task-scoped, short-lived and independently revocable.
- Policy engine and verifier remain outside worker domain.
- Provider configuration must be fingerprinted; drift invalidates evidence and qualification.
- Any provider-specific residual risk must be accepted by an authorized owner before enablement.

## 9. Abuse cases and review questions

Reviewers must answer:
1. Can untrusted code reach any socket, mount, metadata endpoint or identity token that controls the host/provider?
2. Can a worker alter the effective job spec, policy decision, resource limits or network rules after admission?
3. Can two jobs share a writable layer, cache, process namespace, credential, artifact authorization or broker token?
4. What happens if the provider reports termination but the worker continues, or the broker loses contact?
5. Can a stale evidence record survive image/kernel/runtime/network/adapter changes?
6. Can a malicious artifact reach a privileged parser, renderer, CI runner or developer machine without explicit verification?
7. Can a failed cleanup be hidden by retry, status transition or log loss?
8. Which evidence is independently observed, which is provider-declared, and which assumptions remain unknown?

## 10. Residual risk and current decision

This is an initial design model, not a completed security assessment. Provider-specific architecture, data classification, deployment topology, external identity, supply chain and operational response plans remain to be reviewed.

**Current gate:** real dispatch DENIED; mock-only remains the only permitted execution mode. No P1/P2 provider test, P3 hostile test, isolation canary, credential canary, container, VM or agent was run or authorized by this work.


## 11. Critical/high risk ownership and treatment

Ownership is assigned by accountable role, not an invented individual. Names and due dates must be assigned before real execution.

| Risk | Rating | Accountable owner role (name TBD) | Required treatment/evidence | Status |
|---|---|---|---|---|
| Worker escape/control-plane reachability (T-02/T-03) | Critical | Security Lead + Runtime Platform Lead | Separate broker trust domain; per-job VM/microVM or separately administered service; no worker socket/host credentials; independently witnessed P3 evidence | Open; blocks dispatch |
| False/stale isolation evidence (T-14/T-20) | Critical | Security Lead | Independent source attribution, signed evidence, expiry/fingerprint drift invalidation and provider residual-risk decision | Open; blocks qualification |
| Docker socket authority in current Codespaces context (T-03) | Critical | Runtime Platform Lead | Never expose socket to workers; broker outside worker domain; document endpoint/daemon topology; no canary in current Codespace | Open; Docker unqualified |
| Broker confused-deputy/policy substitution (T-04/T-05) | High | Control Plane Lead + Security Lead | AuthN/AuthZ, digest-to-approval binding, strict parser/schema, no passthrough | Draft controls; provider tests pending |
| Credential exfiltration (T-09) | High | Identity/Credentials Lead | Job-bound short-lived grants, audience/scope, revocation, no ambient credentials | Open; no credential broker |
| Malicious artifact/downstream compromise (T-12) | High | Workspace/Verification Lead | Bounded collection, hostile-file handling, isolated scanning, no automatic execution/apply | Draft controls; no pipeline |
| Orphaned worker/failed cleanup (T-15/T-16) | High | Runtime Platform Lead | Termination confirmation, reconciliation, quarantine, revocation, alert/admission control | Open; no provider |
| Resource exhaustion/cost abuse (T-07/T-17) | High | Runtime Platform + FinOps/Operations Lead | Hard limits, admission budgets, monitoring and provider ceiling tests | Open; no provider enforcement |
| Adapter supply-chain compromise (T-19) | High | Software Supply Chain Lead | Pinned/reviewed dependencies, reproducible signed builds, provenance, vulnerability response and revocation | Open; separate plan |

Project Owner is residual-risk acceptance authority with Security Lead review. Adapter authors cannot self-approve isolation evidence. Every risk needs a named individual, due date, evidence link and explicit decision before P2/P3 gates. No Critical risk may be accepted while worker-to-control-plane reachability or mandatory isolation evidence remains unknown.

# DeleGATE — Master roadmap

**Status:** working proposal; architecture/charter decisions are not accepted. **Date:** 2026-12-09. **Baseline:** 96502f50c281c5e4914f61d6d8bfce19c25b3ed3.

## Baseline
The baseline tree contained only README.md and LICENSE. No source, package stack, tests, CI, devcontainer, charter, decision register or research corpus existed. README links to docs/charter.md and docs/decision-register.md, both absent. License is Apache-2.0. No local checkout or target host could be inspected. main is unchanged.

## Phases
| Phase | Goal | Status |
|---|---|---|
| 0 | Repository discovery/bootstrap | PASSED for available read-only discovery; one untracked item remains unidentified |
| 1 | Research and three Track syntheses | CONDITIONAL: partial documentary research; 33 expected reports absent |
| 2 | Architecture/contracts/threat model | IN PROGRESS: design artifacts drafted; formal acceptance delegated to Phase 2A |
| 2A | PEBC Security Hardening & Formal Acceptance | BLOCKED: acceptance package scaffolded; semantic/JCS/network/topology/risk/sign-off evidence pending |\n| 3 | Execution/isolation foundation | BLOCKED for real workers; mock-only |
| 4 | Diagnostics/evidence registry | PARTIAL: target report and Docker metadata reviewed; persistence pending |
| 5 | Delegation MVP | PARTIAL: mock DAG only |
| 6 | Benchmarks/selector evaluation | NOT STARTED |
| 7 | Onboarding/drift | NOT STARTED |
| 8 | Release readiness | NOT READY |

## Direction
Propose a modular monolith with distinct orchestration, deterministic policy, agent adapter, model/provider identity, runtime supervisor, workspace provisioner, isolation provider, evidence registry, diagnostics, evaluation and audit. Mock-only until isolation is operationally verified. Python 3.11+ is a reversible prototype experiment, not an accepted stack.

## Codespaces diagnostic conclusion
The report confirms a reachable Docker daemon, cgroup v2/cgroupfs, default runtime runc and overlayfs storage. Daemon security metadata lists AppArmor default, seccomp builtin and cgroupns, but does not show rootless/userns markers. The current diagnostic process reports Seccomp=0, NoNewPrivs=0, namespace identifiers equal to PID 1, and unlimited CPU/memory cgroup values. Docker uses a Unix-domain socket; it exists with mode `0660`, UID `0`, GID `990` (root and group 990 have filesystem access); current-process group membership, endpoint locality and daemon privilege model remain unknown. See `docs/architecture/isolation/codespaces-host-profile.md` and proposed ADR-0001.

## Validation and controls
Deterministic tests independent of provider credentials; CI Python 3.11–3.13; static review of process args, environment allowlists, paths, policy and redaction. Security probes only in disposable enforced isolation. CI does not establish Codespaces isolation. Work on this branch; user authorized push, but no merge, tag, release or deployment.

## Blockers
Accepted charter/register absent; Docker isolation backend unqualified; endpoint/daemon privilege model unknown; no real-agent or isolation canary tests; research corpus absent; installed CLI versions/auth/ToS/quota unknown; no subagents available (work is sequential).

## Follow-up: Docker socket group access
The user confirmed `process_in_socket_group_990=true`. Since the socket is `root:990` with mode `0660`, the current process has a group-permission path to Docker socket read/write access. Endpoint locality (local versus forwarded/shared), daemon privilege model, and worker-process inheritance remain unknown. Treat the current process's Docker API access as high trust; never expose the raw socket to workers. The backend remains unqualified and real dispatch remains blocked.

## Follow-up: Docker daemon process and mount inspection
A second read-only inspection found a visible `dockerd` process with effective UID 0, no rootless/userns marker in Docker SecurityOptions, an Overlay covering mount for the socket path (socket is not an exact mount point), and identity UID/GID maps for the current process. This makes a rootful daemon the leading hypothesis, but daemon namespace/map comparison and endpoint locality (local versus forwarded/shared) are still unresolved. Current-process GID-990 access to the `root:990` mode-`0660` socket remains confirmed. Treat Docker API access as high trust; never expose it to workers. Backend remains unqualified; real dispatch and canaries remain blocked.

## Follow-up: daemon namespace comparison
The latest user-provided inspection confirms the visible `dockerd` is in user, PID, mount and network namespaces distinct from both the current Codespaces process and PID 1. Its UID/GID map contents match the current process, but this does not make the user namespaces identical. This is consistent with a separate host-side or service-side daemon environment, but does not identify the exact topology. EUID 0 is scoped to the daemon's own namespace in the evidence available; host-root privilege is not established. Endpoint locality remains unknown. The next safe discriminator is a read-only Unix-socket `SO_PEERCRED` check without sending a Docker API request. Docker remains unqualified; real dispatch and canaries remain blocked.

## Follow-up: direct Docker socket peer
The user queried `SO_PEERCRED` on the configured Unix socket. Peer PID 414, UID 0 and GID 0 were returned; PID 414 matched the visible `dockerd` process. Thus the direct peer accepting this connection is the visible daemon, with no evidence of an immediate user-space proxy for this connection. This does not establish whether the daemon is on the VM host or in a managed service/container, and UID 0 does not prove host-root authority. The daemon remains namespace-separated from the Codespaces process. Docker backend remains unqualified; real dispatch and canaries remain blocked.

## Follow-up: daemon procfs and cgroup observation
The user supplied a read-only /proc/414 inspection: dockerd, PID 414, PPid 1, NSpid 414; identity UID/GID maps; namespace symlinks unavailable; cgroup v2 path /init. These observations do not establish that PID 1 is the VM host init, do not identify the daemon's placement, and do not prove host-root authority. Unavailable namespace links are an access/visibility limitation, not evidence that namespaces do not exist; the earlier namespace comparison remains the recorded evidence of separation. Docker remains unqualified; real worker dispatch and isolation canaries remain blocked.

## Follow-up: Codespaces architecture and Runtime Broker direction — 2026-12-09
Official GitHub documentation describes a Codespace as a development container running on a dedicated VM; the repository is cloned onto the VM and mounted into the devcontainer. The user's observations are most consistent with Docker-outside-of-Docker but do not prove exact daemon placement or host-root authority. Do not treat an in-Codespace broker as a security boundary while raw socket access exists. Keep the broker outside the worker trust domain; prefer a separately administered service or per-job VM/microVM for untrusted workloads. See `docs/research/codespaces-runtime-architecture.md`. Mock-only remains.

## Follow-up: provider-neutral Execution Broker Contract — 2026-12-09
PEBC v0.1.0-draft and proposed ADR-0002 are documented in `docs/architecture/execution-broker-contract.md` and `docs/decisions/ADR-0002-provider-neutral-execution-broker-contract.md`. No runtime service, adapter, JSON Schema or provider implementation was created in that increment. Mock-only remains the sole permitted execution mode.

## Follow-up: schema, conformance and threat model — 2026-12-09
Three review artifacts are now drafted:
- Canonical JSON Schema Draft 2020-12 and validation vectors: `schemas/pebc/v0.1.0/`.
- Language-neutral provider conformance catalog and P0–P3 test profiles: `docs/architecture/provider-conformance-suite.md`.
- Execution threat model covering trust domains, attacker capabilities, assets, attack paths, mitigations and test traceability: `docs/security/threat-model-execution.md`.
- Proposed ADR-0003 records the contract-first sequence and acceptance gates.

These are design artifacts, not provider qualification. Schema validation does not replace semantic policy/security checks; API conformance does not prove isolation. No provider tests, containers, VMs, agents, canaries or hostile workloads were run. Real dispatch remains denied; mock-only remains.

## Cross-Artifact Review & Validation — 2026-12-09
Initial reconciliation corrected API request omissions, credential grant binding, network protocol semantics, resource units, UTC timestamps, evidence fingerprint/measurement requirements and zero-output jobs. Conformance traceability now includes AuthN/AuthZ, pre-start gating, effects and independent verification. Threat model now includes role-based owners/treatments. See `docs/architecture/cross-artifact-review.md`.

Dual-validator CI jobs use Python jsonschema and Ajv 2020-12 against shared vectors. Until both jobs are green, validation remains pending. Semantic parser/JCS tests, named risk owners/due dates, topology-specific review and explicit approval remain outstanding.

## Next steps
1. Inspect both validator CI jobs and fix any divergence.
2. Add duplicate-key/parser-limit and RFC 8785 JCS semantic tests.
3. Review DNS/network, lease/state/termination and authentication semantics.
4. Assign named owners/due dates and review Critical/High risks against a concrete topology.
5. Obtain explicit acceptance. Only then design Python interfaces; real dispatch remains denied.


## Phase 2A — PEBC Security Hardening & Formal Acceptance

Phase 2A is a distinct pre-interface acceptance phase. Its purpose is to produce an auditable acceptance package for PEBC v0.1.0, its JSON Schema, provider conformance suite and execution threat model. The phase does not implement Python interfaces, a broker, a provider adapter or an execution runtime.

The phase plan is `docs/execution/pebc-security-hardening-acceptance-plan.md`; the controlled package is `docs/acceptance/pebc-v0.1.0/`.

**Exit gate:** all parser-hardening and JCS tests pass; network semantics are decided and testable; lease/retry/attempt/termination semantics are reconciled; a real broker/provider topology is selected and threat-modelled; every Critical/High risk has a named individual owner, due date, treatment and disposition; cross-artifact contradictions are closed; and required reviewers record explicit acceptance. A missing, unknown or unverified security-critical item keeps the gate BLOCKED.

**Current status:** BLOCKED. The package is a set of controlled templates and baseline evidence, not an acceptance claim. The previous dual-validator CI result (Python jsonschema 10/10 and Ajv 10/10 on the shared structural vectors) is recorded as a limited baseline only. Semantic parser, JCS interoperability, network enforcement, provider topology and formal approvals remain unproven.

**Safety boundary:** Python Interface remains NOT STARTED and gated by P2A acceptance. Real worker dispatch remains DENIED; mock-only remains the sole permitted execution mode. No container, VM, Agent, Canary, escape test or real security test is authorized by this phase scaffold. Any future P3 test requires its own written scope, disposable target, rollback plan, safety review and explicit authorization.

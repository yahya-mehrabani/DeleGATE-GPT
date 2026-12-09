# DeleGATE — Master roadmap

**Status:** working proposal; architecture/charter decisions are not accepted. **Date:** 2026-12-09. **Baseline:** 96502f50c281c5e4914f61d6d8bfce19c25b3ed3.

## Baseline
The baseline tree contained only README.md and LICENSE. No source, package stack, tests, CI, devcontainer, charter, decision register or research corpus existed. README links to docs/charter.md and docs/decision-register.md, both absent. License is Apache-2.0. No local checkout or target host could be inspected. main is unchanged.

## Phases
| Phase | Goal | Status |
|---|---|---|
| 0 | Repository discovery/bootstrap | PASSED for available read-only discovery; one untracked item remains unidentified |
| 1 | Research and three Track syntheses | CONDITIONAL: partial documentary research; 33 expected reports absent |
| 2 | Architecture/contracts/threat model | CONDITIONAL: proposal only; host profile and ADR-0001 drafted |
| 3 | Execution/isolation foundation | BLOCKED for real workers; mock-only |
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

## Next user action
Check whether the current process belongs to numeric group GID 990, without printing usernames or changing permissions. Do not run containers, install/configure privileged Docker, change kernel settings, or start real agents. The report also shows one untracked item; inspect and preserve it locally before any cleanup.

## Blockers
Accepted charter/register absent; Docker isolation backend unqualified; endpoint/daemon privilege model unknown; no real-agent or isolation canary tests; research corpus absent; installed CLI versions/auth/ToS/quota unknown; no subagents available (work is sequential).


## Follow-up: Docker socket group access

The user confirmed `process_in_socket_group_990=true`. Since the socket is `root:990` with mode `0660`, the current process has a group-permission path to Docker socket read/write access. Endpoint locality (local versus forwarded/shared), daemon privilege model, and worker-process inheritance remain unknown. Treat the current process's Docker API access as high trust; never expose the raw socket to workers. The backend remains unqualified and real dispatch remains blocked. The next safe step is read-only clarification of endpoint locality and daemon privilege, not container or agent execution.


## Follow-up: Docker daemon process and mount inspection

A second read-only inspection found a visible `dockerd` process with effective UID 0, no rootless/userns marker in Docker SecurityOptions, an Overlay covering mount for the socket path (socket is not an exact mount point), and identity UID/GID maps for the current process. This makes a rootful daemon the leading hypothesis, but daemon namespace/map comparison and endpoint locality (local versus forwarded/shared) are still unresolved. Current-process GID-990 access to the `root:990` mode-`0660` socket remains confirmed. Treat Docker API access as high trust; never expose it to workers. Backend remains unqualified; real dispatch and canaries remain blocked.


## Follow-up: daemon namespace comparison

The latest user-provided inspection confirms the visible `dockerd` is in user, PID, mount and network namespaces distinct from both the current Codespaces process and PID 1. Its UID/GID map contents match the current process, but this does not make the user namespaces identical. This is consistent with a separate host-side or service-side daemon environment, but does not identify the exact topology. EUID 0 is scoped to the daemon's own namespace in the evidence available; host-root privilege is not established. Endpoint locality remains unknown. The next safe discriminator is a read-only Unix-socket `SO_PEERCRED` check without sending a Docker API request. Docker remains unqualified; real dispatch and canaries remain blocked.


## Follow-up: direct Docker socket peer

The user queried `SO_PEERCRED` on the configured Unix socket. Peer PID 414, UID 0 and GID 0 were returned; PID 414 matched the visible `dockerd` process. Thus the direct peer accepting this connection is the visible daemon, with no evidence of an immediate user-space proxy for this connection. This does not establish whether the daemon is on the VM host or in a managed service/container, and UID 0 does not prove host-root authority. The daemon remains namespace-separated from the Codespaces process. Docker backend remains unqualified; real dispatch and canaries remain blocked.


## Follow-up: daemon procfs and cgroup observation

The user supplied a read-only /proc/414 inspection: dockerd, PID 414, PPid 1, NSpid 414; identity UID/GID maps; namespace symlinks unavailable; cgroup v2 path /init. These observations do not establish that PID 1 is the VM host init, do not identify the daemon's placement, and do not prove host-root authority. Unavailable namespace links are an access/visibility limitation, not evidence that namespaces do not exist; the earlier namespace comparison remains the recorded evidence of separation. Docker remains unqualified; real worker dispatch and isolation canaries remain blocked.


## Follow-up: Codespaces architecture and Runtime Broker direction — 2026-12-09

Official GitHub documentation describes a Codespace as a development container running on a dedicated VM; the repository is cloned onto the VM and mounted into the devcontainer. The user's observations are most consistent with Docker-outside-of-Docker (the socket connects directly to a daemon in a different namespace context), but do not prove exact daemon placement or host-root authority.

Architectural decision proposal: do not treat a broker inside the current Codespace as a security boundary while processes in that trust domain can access the raw Docker socket. Keep the control plane and broker outside the worker trust domain. For untrusted coding agents, prefer a separately administered execution service or per-job ephemeral VM/microVM; Docker may be used inside the VM as a convenience layer. Keep mock-only execution and real dispatch denied until a chosen provider is independently qualified.

See `docs/research/codespaces-runtime-architecture.md` for official sources, evidence correlation, options and proposed trust architecture. No container, agent, canary, permission change or escape test was performed.


## Follow-up: provider-neutral Execution Broker Contract — 2026-12-09

The next architecture increment is contract-first. Docker-specific runtime implementation is paused. A draft logical contract is documented in `docs/architecture/execution-broker-contract.md`, with proposed ADR-0002 in `docs/decisions/ADR-0002-provider-neutral-execution-broker-contract.md`.

The draft covers immutable Job Specifications; task/effect/resource/network/credential envelopes; worker identity and trust domains; submit/status/cancel/lease/artifact/close/capability operations; lifecycle states; immutable workspace snapshots and bounded untrusted artifacts; evidence assurance/freshness/fingerprints; typed errors, retries, cancellation and cleanup; audit; provider conformance and versioning.

No runtime service, adapter, JSON schema, or provider implementation is created in this increment. Mock-only remains the sole permitted execution mode. The draft is not an accepted ADR and does not qualify any provider.

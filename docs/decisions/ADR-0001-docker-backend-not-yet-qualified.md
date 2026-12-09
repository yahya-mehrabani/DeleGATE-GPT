# ADR-0001: Docker is a candidate backend, not yet a qualified isolation boundary

- **Status:** Proposed; not accepted as a project-wide architecture decision
- **Date:** 2026-12-09
- **Context:** Codespaces diagnostic report, schema v1, plus Docker info metadata

## Context

The target Codespaces reports Docker 29.9.2-2 installed and daemon-reachable, using cgroup v2/cgroupfs. Daemon security metadata reports AppArmor default, seccomp builtin and cgroupns. A follow-up reports `runc` as default runtime and `overlayfs` as storage driver. The supplied SecurityOptions do not contain `name=rootless` or `name=userns`; this is no positive evidence of rootless/userns-remap, but does not fully establish daemon privilege or socket ownership/access.

The current process shares user, mount, PID and network namespace identifiers with PID 1, reports Seccomp=0 and NoNewPrivs=0, and the inspected CPU/memory cgroup limits are unlimited. Effective capabilities are zero. The Docker CLI endpoint scheme is `unix`, indicating a Unix-domain socket. The socket exists and reports mode `0660`, UID `0` and GID `990`, so filesystem permissions grant read/write to root and that group, not to other users. Whether the current process belongs to GID 990, whether the socket is forwarded/shared, daemon privilege, and effective worker-container configuration remain unknown.

The host diagnostic is observational and did not launch containers or test isolation. It cannot certify the Docker daemon or any future worker.

## Decision proposal

1. Retain the deterministic mock as the only permitted execution mode.
2. Treat Docker as a candidate substrate for a future runtime provider, not as an approved sandbox.
3. Require a trusted runtime broker; never give an agent raw Docker socket/API access.
4. Keep policy, evidence, audit and verification outside the worker trust boundary.
5. Fail closed unless the effective worker configuration is constrained and verified, including identity, capabilities, seccomp, AppArmor, filesystem, network, resource and credential boundaries.
6. Do not run real agents or hostile isolation tests in the current Codespaces until a separate threat-modelled canary plan is reviewed and explicitly authorized.

## Consequences

- No Docker worker adapter or real dispatch should be enabled by this ADR.
- A Docker provider interface may be designed independently of a claim that the current host is safe.
- Evidence must distinguish daemon metadata from effective per-container controls.
- Unknown values remain Unknown and cannot satisfy an isolation gate.
- The current diagnostic report is stored as a reviewed observation, not as Verified isolation evidence.

## Revisit when

Unix-socket group membership/access and daemon privilege model are understood, the runtime broker's privilege model is documented, enforceable worker limits are demonstrated, and a disposable canary plan has explicit pass/fail criteria and cleanup guarantees.


## Follow-up evidence — 2026-12-09

The supplied check `process_in_socket_group_990=true` confirms that the current process belongs to GID `990`. Given the socket's observed owner/mode `root:990` / `0660`, this process has a group-permission path to Docker socket read/write access. Treat this as a high-trust capability. It does not by itself establish daemon privilege, endpoint locality, or whether separately launched workers inherit socket access. The raw socket and equivalent daemon credentials must never enter the worker trust boundary. This finding reinforces the proposed trusted runtime broker requirement; it does not qualify Docker as an isolation boundary. Real dispatch remains denied.


## Follow-up evidence — daemon process and mount topology — 2026-12-09

A further read-only inspection reports: Unix endpoint; no `rootless` or `userns` SecurityOptions marker; Docker socket is not an exact mount point and is covered by an Overlay mount; a visible `dockerd` process has effective UID 0; current-process UID/GID maps are identity maps (`0 0 4294967295`).

This makes a rootful daemon the leading hypothesis, but it is not a complete privilege/topology proof. The daemon's own namespace identifiers and UID/GID maps have not yet been compared with the current process, PID 1, or each other. Endpoint locality (local daemon versus forwarded/shared endpoint) remains unresolved. The Overlay mount result does not by itself prove locality.

The current process's GID-990 socket access remains confirmed from the preceding check. The current process must be treated as holding a high-trust Docker API capability. No untrusted worker may receive the socket or equivalent daemon access.

The decision proposal is unchanged: Docker remains an unqualified candidate backend; mock-only execution remains the only permitted execution mode; real dispatch and isolation canaries remain blocked pending a reviewed, explicitly authorized plan.


## Correction / follow-up — daemon namespace comparison — 2026-12-09

The latest read-only result shows that the visible `dockerd` has different user, PID, mount and network namespace identifiers from both the current Codespaces process and PID 1. Its UID/GID map contents match those of the current process, but map equality does not imply namespace identity. The result is consistent with a daemon in a separate host-side or service-side environment; it does not identify which.

The daemon's effective UID 0 is scoped to its own user namespace in the evidence available. Host-root authority is **not established**. The earlier description of the daemon as "likely rootful" should therefore be treated as an unverified hypothesis, not a finding. Endpoint topology and locality remain unknown.

The updated gate is: daemon namespace separation **confirmed**; daemon host-root privilege **unknown**; endpoint topology **unknown**; current process socket access via GID 990 **confirmed**; Docker remains unqualified and real dispatch/canaries remain blocked. A read-only Unix-socket `SO_PEERCRED` check (no Docker API request) is the next useful discriminator.


## Follow-up evidence — direct Unix-socket peer — 2026-12-09

The user queried `SO_PEERCRED` on the configured Unix socket without sending a Docker API request. The peer credentials were PID 414, UID 0, GID 0, and the peer PID matched the single visible `dockerd` process.

This confirms that, for this connection, the immediate Unix-socket peer was the visible `dockerd` process; a separate user-space proxy is not indicated as the immediate acceptor. It does not reveal whether the daemon is on the Codespaces VM host or in a separate managed service/container. UID/GID 0 is not proof of host-root authority because user-namespace scope remains relevant.

Current process socket access via GID 990 remains confirmed. Daemon namespace separation from the Codespaces process remains confirmed. Daemon placement and host privilege remain unknown. Docker remains unqualified; no canary or real dispatch is authorized.


## Follow-up evidence — daemon procfs profile — 2026-12-09

The user reports /proc/414 as dockerd, PID 414, PPid 1, NSpid 414; identity UID/GID maps; namespace symlinks for user/PID/mount/network/cgroup all unavailable; and cgroup v2 membership 0::/init.

This does not establish that PID 1 is the VM host init or that /init identifies a particular container/service boundary. Unavailable namespace symlinks mean the namespace inode identifiers could not be read in this inspection; this neither proves namespaces absent nor overrides the earlier namespace comparison showing separation from the Codespaces process. Identity maps do not establish host-root authority.

Daemon placement and host-root privilege remain unknown. The direct socket peer finding remains valid for the observed connection. Docker remains unqualified; mock-only execution remains required and real dispatch/canaries remain blocked.


## Follow-up decision proposal — Codespaces architecture research — 2026-12-09

Official GitHub documentation describes the Codespace devcontainer as running on a dedicated VM, with the repository mounted from the VM into the devcontainer. The user's namespace and direct socket-peer observations are most consistent with Docker-outside-of-Docker, but do not prove the exact daemon placement or host privilege.

**Additional proposed decision:**
- Reject a Runtime Broker running inside the current Codespace as a security boundary while untrusted processes can directly access the Docker socket.
- Keep the broker and control plane outside the worker trust domain.
- Prefer a separately administered execution service or per-job ephemeral VM/microVM for untrusted agent workloads. Docker may run inside that VM as a convenience layer, not as the outer trust boundary.
- Keep mock-only execution until the chosen provider demonstrates enforceable identity, filesystem, network, resource, credential and lifecycle controls.

A broker wrapper is not a security boundary if its callers can bypass it through the raw Docker socket. The current process's confirmed GID-990 socket access makes this concern concrete. No permission changes, container launches, canaries or escape tests were performed.

Research details and official sources: `docs/research/codespaces-runtime-architecture.md`. This remains a proposal; project-wide ADR acceptance is still pending.

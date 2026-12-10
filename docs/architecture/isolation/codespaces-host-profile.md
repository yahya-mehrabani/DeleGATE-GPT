# Codespaces host profile — diagnostic review

**Evidence date:** 2026-12-09  
**Diagnostic schema:** 1  
**Repository head reported by the collector:** `ab8c52691a97`  
**Status:** Observed profile; not a security certification.

## Executive decision

Docker is installed and its daemon is reachable, so Docker is a plausible backend to investigate. The available evidence does **not** qualify this Codespaces environment as a safe boundary for untrusted coding agents. Keep real worker dispatch disabled and retain the mock-only execution path.

The most important distinction is between (a) the security posture of the current Codespaces process/container, (b) the Docker daemon's advertised configuration, and (c) the effective configuration of a future worker container. This report only gives partial evidence for the first two and none for the third.

## Observed facts

| Area | Reported value | Evidence interpretation |
|---|---|---|
| OS / kernel | Ubuntu 24.04.5 LTS; Azure Linux kernel 6.8.0-1070 | Observed platform metadata |
| Architecture | x86_64 | Observed |
| Python | 3.14.2 | Present; outside the currently documented CI matrix (3.11–3.13) |
| Namespace comparison | user, mount, PID and network all `false` versus PID 1 | Current process shares these namespace identifiers with PID 1; this does not establish whether PID 1 is host or container init |
| Process Seccomp | `0` | Current process reports no seccomp filter |
| NoNewPrivs | `0` | Current process does not report no-new-privileges |
| Effective capabilities | `0000000000000000` | No effective Linux capabilities reported for current process |
| User namespaces | max 31737; unprivileged clone setting 1 | Kernel settings appear to permit user namespaces; actual creation/mapping was not tested |
| cgroup | v2; controllers include cpu, memory, pids | Controllers are available in the reported hierarchy |
| cgroup limits | CPU `max 100000`; memory `max`; PIDs `9521` | CPU and memory are unlimited at the inspected cgroup; a PID ceiling is reported |
| Docker | client and daemon reachable; server 29.9.2-2 | Docker is available to this environment |
| Docker cgroups | cgroupfs; v2 | Daemon-reported configuration |
| Docker security options | AppArmor default, seccomp builtin, cgroupns | Daemon-reported options; not proof of worker-container enforcement |
| Docker runtime | `runc` | OCI runtime selected by the daemon; not itself a stronger sandbox |
| Docker storage | `overlayfs` | Storage driver; not an isolation guarantee |
| Docker rootless/userns | No `name=rootless` or `name=userns` marker in the supplied SecurityOptions | No positive evidence of rootless mode or userns-remap; absence is not a complete daemon privilege audit |
| Docker endpoint | `unix` scheme; socket exists; mode `0660`; UID `0`; GID `990` | Root-owned, group-writable Unix socket; only owner/group have filesystem permission. Whether the current process belongs to GID 990 remains unknown |
| Podman | unavailable | No Podman path currently observed |
| Agent CLIs | Claude Code, Codex CLI, Antigravity CLI unavailable | No local CLI adapter smoke test is currently possible |
| Devcontainer config | absent | No repository-owned devcontainer policy was detected |
| Git working tree | 0 modified/deleted; 1 untracked | One untracked item exists; its identity/content was not collected and must not be overwritten |

## What this evidence does not establish

- Whether the Docker daemon is rootless, uses user-namespace remapping, or is shared/forwarded behind the Unix socket.
- Whether the current process belongs to GID 990, whether supplementary group membership or ACLs grant socket access, and whether a worker process could access it; whether the current user can create privileged containers or mount sensitive host paths.
- Which daemon flags, default seccomp profile, or effective AppArmor profile a future worker would receive.
- Whether worker containers can access host services, metadata endpoints, sibling containers, or credentials.
- Whether cgroup limits can be delegated and enforced for nested worker containers.
- Whether the kernel, daemon, or Codespaces host configuration is managed by an external control plane.
- Whether any namespace, seccomp, filesystem, network, or credential-isolation escape tests pass.

A successful `docker info` query only proves that the diagnostic user can query the daemon. Depending on daemon privilege and socket exposure, Docker API access can itself be a high-trust capability. Do not mount the raw Docker socket into workers.

## Candidate backend direction

Treat Docker as a **candidate execution substrate**, not as a certified sandbox. Before implementation can be enabled, the architecture should separate the trusted orchestration/control plane from the untrusted worker plane:

1. Keep policy evaluation and evidence storage outside worker control.
2. Do not expose the Docker socket or unrestricted daemon API to agents.
3. Put container creation behind a narrowly scoped trusted runtime broker.
4. Require explicit resource ceilings for CPU, memory, PIDs, disk and wall-clock time; reject missing/unlimited limits.
5. Use non-root identities, dropped capabilities, no-new-privileges, read-only base filesystems, narrowly scoped writable workspaces, and an explicit seccomp/AppArmor policy.
6. Deny network by default; add explicit destinations only when a reviewed task requires them.
7. Do not pass host credentials, SSH agents, cloud metadata access, or ambient environment variables into workers.
8. Treat workspace input and worker output as untrusted; verify changes independently outside the worker.
9. Bind runtime evidence to a fingerprint of the complete effective configuration and expire it on any relevant drift.

These are design requirements, not claims about the current Codespaces environment.

## Additional evidence required

Before a disposable, non-hostile canary is considered, collect read-only Docker metadata for:

- whether `rootless` or `userns` appears in daemon security options;
- default runtime and storage driver (now observed: `runc` and `overlayfs`);
- socket ownership, mode/group access, and whether the Unix socket is local to this Codespace or forwarded/shared;
- whether the intended broker can enforce non-privileged containers and resource limits.

Then review the threat model and define the canary's exact scope, cleanup, expected controls, and abort conditions. No escape payloads, hostile workloads, or real agents should be run as part of this metadata step.

## Gate outcome

- Host diagnostics: **PASSED** (report received and reviewed).
- Docker metadata review: **PARTIAL** (runtime/storage and socket metadata known; group membership, endpoint locality, and daemon privilege model unknown).
- Docker backend qualification: **NOT PASSED / INSUFFICIENT EVIDENCE**.
- Isolation canary: **NOT AUTHORIZED YET**.
- Real interactive or unattended agent dispatch: **DENIED**.
- Mock-only workflows: **REMAIN ALLOWED**.


## Follow-up: socket group membership confirmed

The user supplied the result `process_in_socket_group_990=true`. This confirms that the current Codespaces process belongs to numeric group GID `990`. Combined with the observed Docker socket owner/mode `root:990` / `0660`, the process has a group-permission path to read/write the Docker socket. Treat Docker API access from this process as a high-trust capability; depending on daemon privilege and endpoint topology, it may provide broad host control. This does **not** prove the daemon is rootful, that the socket is local rather than forwarded/shared, or that a separately launched worker inherits this access. Never expose the socket, its containing directory, or equivalent daemon credentials to an untrusted worker. Docker remains unqualified; real dispatch remains denied.

Next read-only evidence: establish whether the Unix socket is local to this Codespace or forwarded/shared, and document the daemon privilege model. Do not run containers or agents as part of this metadata step.


## Follow-up: daemon process and mount topology observations — 2026-12-09

The user supplied a second read-only inspection with these results:

- Docker context is available and the endpoint scheme is `unix`.
- Daemon SecurityOptions still report AppArmor default, seccomp builtin and cgroupns; neither a `rootless` nor `userns` marker is present.
- The socket is not an exact mount point. Its covering mount is `overlay`, and the reported mount root is `/`.
- A `dockerd` process is visible and its effective UID is `0`.
- The current process reports identity mappings for both UID and GID: `0 0 4294967295`.

### Interpretation and confidence

These observations strengthen the working hypothesis that the visible Docker daemon is rootful and that the current process is not running in a remapped user namespace. They do not conclusively establish the daemon's full privilege model: the inspection did not compare the daemon's own user/PID/mount/network namespace identities and UID/GID maps with those of the current process, nor establish whether the daemon is local to the Codespace VM or exposed through an intermediate/forwarded arrangement.

The socket not being an exact mount point, together with an Overlay covering mount, means this inspection did not find evidence that the socket itself is mounted as a separate bind mount at its path. It does not prove that the daemon endpoint is local or exclude forwarding/proxying elsewhere in the stack.

Combined with the earlier confirmed fact that the current process belongs to GID 990 and the socket is `root:990` mode `0660`, the current process has a group-permission path to Docker socket read/write access. This remains a high-trust capability. Do not expose the socket or equivalent API access to untrusted workers.

### Remaining read-only checks

Compare the namespace inode identifiers and UID/GID maps for the current process, PID 1 and the visible `dockerd` process; record only equality/inequality and whether maps match, not raw host paths or command lines. Also inspect the socket's inode/device and mount metadata only as needed to determine whether any proxy or forwarding process is involved. No containers, agents, canaries, privilege changes or hostile tests are authorized by this metadata review.

### Gate update

- Docker daemon privilege model: **LIKELY ROOTFUL; NOT FULLY VERIFIED** (visible `dockerd` effective UID 0; no rootless/userns markers; daemon namespace/map comparison pending).
- Endpoint locality: **UNRESOLVED**.
- Current process Docker socket access: **CONFIRMED VIA GROUP 990**.
- Docker backend qualification: **NOT PASSED / INSUFFICIENT EVIDENCE**.
- Isolation canary and real worker dispatch: **NOT AUTHORIZED / DENIED**.


## Correction / follow-up: daemon namespace comparison — 2026-12-09

The user supplied a read-only comparison for the current process, PID 1 and the single visible `dockerd` process. Current process and PID 1 share user, PID, mount and network namespace identifiers. The visible `dockerd` differs from both in all four namespace types. The daemon's UID/GID maps each compare equal to the current process's maps.

This establishes that the visible daemon process is in distinct user, PID, mount and network namespaces from the Codespaces process and PID 1. Equal UID/GID map contents do not mean the user namespaces are the same; namespace identity is separately established as different. The result is consistent with a daemon running in a separate host-side or service-side execution environment, but does not distinguish a VM-host daemon from a separate service/container or an intermediate arrangement.

The prior wording "likely rootful" is too strong as a conclusion from EUID 0 alone. The visible daemon has EUID 0 in its own user namespace; without establishing the daemon's relationship to the initial user namespace and the host's privilege boundary, host-root authority is not proven. The absence of Docker's rootless/userns SecurityOptions markers remains evidence, but is not a full privilege audit.

The socket is not reported as an exact mount point and its covering mount is Overlay. This still does not determine endpoint locality or rule out a proxy/forwarding layer.

### Updated gate

- Daemon namespace separation from Codespaces process: **CONFIRMED** (user/PID/mount/network all differ).
- Daemon UID/GID map contents equal current process maps: **CONFIRMED**; this does not collapse the distinct user namespaces.
- Daemon host-root privilege: **UNKNOWN** (EUID 0 is scoped to its own user namespace until proven otherwise).
- Endpoint topology (VM host vs service/container vs proxy/forwarding): **UNKNOWN**.
- Current process Docker socket group access via GID 990: **CONFIRMED**.
- Docker backend qualification: **NOT PASSED / INSUFFICIENT EVIDENCE**.
- Real worker dispatch and isolation canary: **DENIED / NOT AUTHORIZED**.

Next safe check: query Unix-socket peer credentials (`SO_PEERCRED`) on the configured endpoint without sending an HTTP/API request, then compare the peer PID/UID/GID with the visible `dockerd` process and its namespace identifiers. A matching peer PID would show the socket connects directly to that visible process in this namespace view; a different peer would suggest an intermediary, but even that does not alone identify the ultimate daemon host.


## Follow-up: Unix-socket peer credentials — 2026-12-09

The user connected to the configured Unix socket and queried `SO_PEERCRED` without sending a Docker API request. Result: peer PID `414`, UID `0`, GID `0`; the peer PID matched the one visible `dockerd` process.

### Interpretation

At the time of this check, the process accepting the Unix-socket connection was the same process identified as `dockerd` in the current /proc view. This is direct-peer evidence and makes a separate user-space proxy as the immediate socket acceptor unlikely for this connection. It does not identify whether that daemon runs on the Codespaces VM host, in a separate service/container, or in another managed environment. It also does not establish host-root authority: the reported UID/GID and the daemon's EUID are scoped by the relevant user-namespace credential mappings, and daemon host privilege has not been proven.

Combined evidence:
- Current Codespaces process has group-permission access to the socket via GID 990 (socket mode `0660`, owner `root:990`).
- Socket peer PID equals the visible `dockerd` PID.
- `dockerd` is in user/PID/mount/network namespaces distinct from the current process and PID 1.
- The daemon UID/GID map contents match the current process's maps, while user namespace identity differs.
- Docker SecurityOptions do not report rootless/userns markers.
- Exact daemon placement and host privilege remain unknown.

### Gate update

- Direct socket peer is visible `dockerd`: **CONFIRMED FOR THIS CONNECTION**.
- A user-space proxy as the immediate peer: **NO EVIDENCE; UNLIKELY FOR THIS CONNECTION**.
- Daemon namespace separation from Codespaces process: **CONFIRMED**.
- Daemon host-root privilege: **UNKNOWN**.
- Daemon placement (VM host vs managed service/container): **UNKNOWN**.
- Current process socket access: **CONFIRMED**.
- Docker backend qualification: **NOT PASSED**; real worker dispatch and isolation canaries remain denied.

A remaining read-only step is to characterize the daemon's namespace relationship to the host/initial namespace and its cgroup/container placement, if visible and permitted. Do not infer the host's identity or privilege from UID 0 alone.


## Follow-up: daemon procfs profile — 2026-12-09

The user supplied a read-only inspection of /proc/414 for the visible dockerd process:

- Name: dockerd, Pid: 414, PPid: 1, NSpid: 414.
- UID and GID maps each report 0 0 4294967295.
- Namespace symlinks for user, PID, mount, network and cgroup all returned UNAVAILABLE.
- The cgroup membership line is 0::/init (unified cgroup v2 hierarchy).

### Interpretation

The process name/PID are consistent with the previously identified direct Unix-socket peer. PPid: 1 only identifies the parent as PID 1 in the procfs view used for this inspection; it does not identify that PID 1 as the VM host init. NSpid: 414 is the only PID value exposed in this view and does not locate the daemon in the host/service hierarchy.

The identity UID/GID map contents are observations about the maps exposed for this process. They do not prove that the daemon's user namespace is the initial host namespace or that EUID/UID 0 carries host-root authority.

All namespace symlinks being unavailable means this inspection could not read the daemon's namespace inode identifiers. It does not mean those namespaces do not exist, and it does not contradict the earlier comparison that reported the daemon's user/PID/mount/network namespace identifiers as different from the Codespaces process and PID 1. The reason for the access failure is unknown from this output.

The cgroup line 0::/init places the process at /init in the cgroup hierarchy visible through this procfs view. Without the corresponding cgroup namespace and mount-root context, this path cannot distinguish a VM-host service from a container/service boundary or identify the orchestrator.

### Updated gate

- Direct socket peer is the visible dockerd: CONFIRMED FOR THE OBSERVED CONNECTION.
- Daemon namespace separation from Codespaces process: CONFIRMED BY PRIOR COMPARISON; namespace inode links could not be re-read in this check.
- Daemon host-root privilege: UNKNOWN.
- Daemon placement/topology: UNKNOWN.
- PPid: 1, NSpid: 414, cgroup /init: OBSERVED; NOT TOPOLOGY-PROOF.
- Docker backend qualification: NOT PASSED.
- Real worker dispatch and isolation canaries: DENIED / NOT AUTHORIZED.

No further privilege probing, container launch, agent execution or canary is authorized by this metadata result.


## Follow-up: official GitHub Codespaces architecture research — 2026-12-09

Official GitHub documentation describes a Codespace as a Docker development container running on a dedicated VM. The repository is cloned onto the VM and mounted into the devcontainer; the user connects inside the devcontainer and has limited access to the outer VM host. GitHub's security documentation states that each Codespace has its own newly built VM and isolated network.

The Dev Container Templates documentation distinguishes Docker-outside-of-Docker (access to the host's Docker installation, with containers created on the host) from Docker-in-Docker. GitHub's private-registry guide also describes Docker-in-Docker availability in a running Codespace for pulling private images. These documents describe supported configurations but do not disclose the exact daemon process placement for this specific Codespace.

Combined with the prior namespace comparison and SO_PEERCRED peer PID matching the visible dockerd, the user's observations are most consistent with a Docker daemon outside the current devcontainer, likely in an outer VM/host-side environment. Exact placement and privilege remain unverified. The later unavailable /proc/414/ns links and cgroup path /init do not change this conclusion or identify the topology.

### Runtime Broker decision

A broker process inside the current Codespace is not a security boundary while the current process has direct group-permission access to the Docker socket. A wrapper API cannot prevent bypass if untrusted processes in the same trust domain can reach the raw socket.

For DeleGATE's production direction, keep the control plane and broker outside the worker trust domain and prefer a separately administered execution service or per-job ephemeral VM/microVM. Docker may be used inside that isolated VM as an implementation detail. Do not expose host daemon credentials or socket to workers. The current Codespace may remain a development/test environment for trusted code, but its Docker backend is not qualified for untrusted agent execution.

See `docs/research/codespaces-runtime-architecture.md` for source-backed analysis and the proposed trust architecture. Mock-only execution and the real-dispatch denial remain in force.

Official sources:
- https://docs.github.com/en/codespaces/about-codespaces/deep-dive
- https://docs.github.com/en/codespaces/reference/security-in-github-codespaces
- https://docs.github.com/en/codespaces/about-codespaces/what-are-codespaces
- https://docs.github.com/en/codespaces/reference/allowing-your-codespace-to-access-a-private-registry
- https://github.com/devcontainers/templates/tree/main/src/docker-outside-of-docker
- https://github.com/devcontainers/templates/tree/main/src/docker-in-docker

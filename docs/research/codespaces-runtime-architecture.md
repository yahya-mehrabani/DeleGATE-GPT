# GitHub Codespaces runtime architecture and DeleGATE isolation implications

**Research date:** 2026-12-09  
**Scope:** Official GitHub documentation and the user's read-only Codespaces observations.  
**Status:** Architecture assessment; not a security certification and not an accepted ADR.

## Executive summary

Official GitHub documentation describes a Codespace as a development container running on a dedicated VM. The repository is cloned onto the VM and mounted into the development container; the user connects inside that container and has limited access to the outer VM host. GitHub states that each Codespace is hosted on its own newly built VM and that two Codespaces are not co-located on the same VM.

The user's observations are consistent with a Docker daemon outside the devcontainer boundary: the current Codespaces process and PID 1 share namespace identities, while the visible `dockerd` was previously observed in different user/PID/mount/network namespaces; the configured Unix socket's `SO_PEERCRED` peer PID matches that visible daemon. The most plausible model is therefore Docker-outside-of-Docker (a daemon in the outer VM/host-side environment), rather than a daemon nested in the current devcontainer. This is an evidence-based working hypothesis, not a proven placement: the latest `/proc/414` namespace links were unavailable, cgroup path `/init` is not topology proof, and the exact host/service boundary is not exposed by the available evidence.

**Architecture conclusion:** a Runtime Broker running inside the same Codespace trust domain is not a sufficient security boundary if arbitrary code in that Codespace can reach the Docker socket. A broker can be useful as an API/policy abstraction, but it cannot be treated as a security boundary while untrusted processes retain direct daemon access. For production-grade untrusted-agent execution, prefer a separately administered execution service or per-job ephemeral VM/microVM boundary, with the control plane and broker outside the worker trust domain. Keep the current implementation mock-only.

## 1. What official GitHub documentation establishes

### 1.1 Codespace layering

GitHub's "Deep dive into Codespaces" documents this creation sequence:

1. GitHub assigns a dedicated/private VM to the Codespace.
2. The repository is shallow-cloned into `/workspaces` on that VM.
3. A Docker container is created as the development environment using `devcontainer.json` and optionally a Dockerfile.
4. The workspace is mounted into the devcontainer, and the user connects to that container.

The same documentation notes that a dedicated VM allows the user to have full root access to their container when needed. The separate security guide says each Codespace uses its own newly built VM and network, and two Codespaces are never co-located on the same VM.

Sources:
- https://docs.github.com/en/codespaces/about-codespaces/deep-dive
- https://docs.github.com/en/codespaces/reference/security-in-github-codespaces
- https://docs.github.com/en/codespaces/about-codespaces/what-are-codespaces

### 1.2 What Docker access from inside a devcontainer can mean

The Dev Container Templates project distinguishes:
- **Docker outside of Docker:** access the host's Docker installation from inside a devcontainer. Containers are created on the host. In Codespaces, the workspace path is available in the same location on host and container.
- **Docker in Docker:** a separate Docker-in-Docker arrangement, which may be preferable when nested containers need to mount folders from the devcontainer.

Sources:
- https://github.com/devcontainers/templates/tree/main/src/docker-outside-of-docker
- https://github.com/devcontainers/templates/tree/main/src/docker-in-docker

GitHub's private-registry documentation says that Docker-in-Docker is available in a running Codespace for pulling private images after the `onCreateCommand` lifecycle hook, but not during prebuild creation. This describes a supported workflow and does not, by itself, specify the exact daemon process placement for every Codespace configuration.

Source:
- https://docs.github.com/en/codespaces/reference/allowing-your-codespace-to-access-a-private-registry

### 1.3 Security implications of the documented model

GitHub documents a dedicated VM per Codespace and network isolation between Codespaces. This is a platform-level boundary between Codespaces, not a guarantee that a Docker socket exposed inside one Codespace is safe to delegate to arbitrary processes within that same Codespace.

GitHub also states that the connected user is inside the devcontainer and has limited access to the outer Linux VM host. The phrase "limited access" must not be interpreted as "no host-level capabilities": the user's observed Docker socket connection reaches a daemon process in a different namespace context, and Docker API access is a high-trust capability whose effective authority depends on daemon placement and configuration.

## 2. Correlation with observed environment evidence

| Observation | What it supports | What it does not prove |
|---|---|---|
| Current process and PID 1 shared user/PID/mount/network namespace identifiers | Current shell is in the devcontainer's PID-1 namespace context | PID 1 is the outer VM's init |
| Visible `dockerd` differed from current process and PID 1 in user/PID/mount/network namespaces | Daemon is outside the current process's namespace set | Exact daemon host, VM boundary or privilege |
| `SO_PEERCRED` returned PID 414, matching visible `dockerd` | Configured Unix socket connected directly to that daemon process for the observed connection | Whether daemon is on VM host or another managed service boundary |
| Socket owner/mode `root:990`, `0660`; current process belongs to GID 990 | Current Codespaces process has a group-permission path to Docker socket read/write access | Whether all child processes inherit the group, or the daemon's full authority |
| `dockerd` reports EUID 0 and identity UID/GID maps | UID 0 is reported in the daemon's visible procfs context | Host-root authority |
| `/proc/414/ns/*` unavailable in later inspection | Namespace identifiers could not be read in that inspection | Namespaces do not exist; this does not invalidate the earlier comparison |
| `PPid=1`, `NSpid=414`, cgroup v2 path `/init` | Values visible in the procfs/cgroup view | Host PID hierarchy or container/service identity |

### Working hypothesis

The combined official architecture and process/socket observations are most consistent with Docker-outside-of-Docker: the devcontainer talks to a daemon in an outer host-side environment. GitHub's public documentation does not give enough detail to certify the exact process topology of this particular Codespace. The daemon's placement should therefore remain **likely outer-VM/host-side, exact topology unverified**.

## 3. Runtime Broker options

### Option A — Broker inside the existing Codespace

**Not acceptable as a security boundary for untrusted agents in the current configuration.**

A broker could validate task requests and expose a narrow API, but the current Codespace process itself has direct group-permission access to the Docker socket. Unless direct access is removed by a platform-supported, independently verified control, an untrusted process in the same trust domain may bypass the broker and call Docker directly. A wrapper around a privileged socket is not a security boundary when its callers can reach the socket independently.

This option may be used for local development convenience only, with trusted code and no claim of adversarial isolation.

### Option B — Broker in a separate trusted service, workers on the Codespace VM

**Potentially viable for a controlled prototype, but not yet qualified.**

The broker must be outside the worker's trust domain and must own the only daemon credential. The worker must have no socket path, daemon credentials, group membership, or alternate Docker API route. The broker API should expose task-level operations, not arbitrary Docker arguments or generic container-creation primitives. The host/VM boundary and effective worker controls must be documented and independently verified.

The current Codespace's observed socket exposure means this cannot be achieved merely by starting another process inside the same devcontainer. It would require a separately controlled service/host arrangement not established by current evidence.

### Option C — Separate execution service or per-job ephemeral VM/microVM

**Recommended production direction for untrusted coding agents.**

Keep orchestration, deterministic policy, evidence, credentials and audit in a trusted control plane. Submit a signed, bounded job specification to a separately administered execution service. Each job receives a disposable VM/microVM or equivalent strong isolation boundary, a narrowly scoped workspace snapshot, explicit resource ceilings, and default-deny network policy. Destroy the execution environment after collecting bounded outputs. Verify results outside the worker environment.

A container runtime can still be used inside the isolated VM for convenience, but the VM/microVM is the outer security boundary. This reduces reliance on the Codespace's Docker daemon and its opaque host-side topology.

## 4. Recommended trust architecture

```text
Trusted control plane
  - deterministic policy / approvals
  - capability and evidence registry
  - audit log / independent verifier
  - credential broker (short-lived, task-scoped)
             |
             | signed, bounded job specification
             v
Trusted execution broker (separate trust domain)
  - validates task schema and policy decision
  - allocates isolated ephemeral execution environment
  - enforces resource, network, identity and time limits
  - never exposes host daemon credentials to worker
             |
             v
Disposable worker VM / microVM
  - untrusted agent + task workspace snapshot
  - no control-plane credentials
  - no host socket / metadata / ambient secrets
  - restricted egress, bounded artifacts
             |
             v
Untrusted result bundle
             |
             v
Independent verifier in trusted control plane
```

The broker should expose task-oriented methods such as `create_job`, `get_job_status`, `cancel_job`, and `collect_artifacts`; it should not expose generic Docker API passthrough. Job specifications must be schema-validated, policy-authorized and bounded. Worker output is untrusted input.

## 5. Required controls and qualification gates

Before any real dispatch:
- Broker and control plane must be outside the worker trust domain.
- Workers must not have Docker socket access, daemon credentials, host mounts, host PID/network namespaces, or cloud metadata access.
- Per-job CPU, memory, process, disk, wall-clock and artifact-size limits must be mandatory and fail closed.
- Filesystem must be ephemeral with a narrow workspace mount; no host root or home-directory mounts.
- Network must be default-deny with explicit, auditable egress exceptions.
- Credentials must be short-lived, task-scoped and delivered only through a trusted broker; no ambient environment or SSH-agent forwarding.
- Logs, process output and artifacts must be treated as hostile data and size-limited.
- Independent verification must run outside the worker.
- Runtime evidence must bind to the exact image digest, kernel/runtime version, policy bundle, network policy and effective resource configuration, with drift invalidation.
- A threat model, canary scope, cleanup plan, pass/fail criteria and explicit authorization must precede any isolation canary.

## 6. Decision

1. **Do not implement or enable a Docker-socket-backed Runtime Broker inside the current Codespace as an isolation boundary.**
2. Keep the current DeleGATE runtime mock-only.
3. Continue designing a provider-neutral execution broker interface, but target an external, separately administered execution service or per-job VM/microVM backend.
4. Treat Docker inside a per-job VM as an implementation detail, not the primary hostile-code boundary.
5. Revisit a Codespaces-hosted Docker provider only if a separate broker trust domain and absence of worker socket access can be demonstrated without relying on assumptions about undocumented host internals.

## 7. Open questions (not blockers for the architectural direction)

- Does the specific Codespaces image/configuration expose a host Docker socket or a managed daemon endpoint, and what exact VM-side service owns it?
- What mechanism does the platform use to expose the socket to the devcontainer?
- Can the platform support a broker outside the devcontainer while denying direct Docker API access to all untrusted processes?
- Which external execution substrate offers the required VM/microVM isolation, egress controls, lifecycle, evidence and cost profile?

No container, agent, canary, permission change, daemon reconfiguration or escape test was performed for this research.

# Provider-neutral Execution Broker Contract (PEBC)

- **Version:** 0.1.0-draft
- **Status:** Proposed interface contract; not accepted and not implemented
- **Scope:** DeleGATE control-plane to isolated execution-provider boundary
- **Non-goal:** This document does not qualify Docker, Firecracker, a cloud service, or any other provider as secure.

## 1. Design goals and invariants

The contract defines task-level execution semantics without exposing provider-specific primitives. An implementation may use containers, VMs, microVMs, remote execution services, or a future substrate, but callers must not depend on those details.

Normative terms **MUST**, **MUST NOT**, **SHOULD**, and **MAY** express contract requirements.

1. The deterministic DeleGATE policy engine remains authoritative. A worker, provider, plugin, model, or artifact MUST NOT grant itself additional permissions.
2. The broker MUST be in a trusted administrative/security domain separate from untrusted worker code.
3. Workers MUST NOT receive host daemon sockets, provider control-plane credentials, broker credentials, or unrestricted infrastructure APIs.
4. Unknown, missing, stale, contradictory, or unverifiable security properties MUST fail closed for real dispatch.
5. Every execution MUST be bound to an immutable Job Specification digest, a provider environment identity, a policy decision, and evidence describing effective controls.
6. Provider selection MUST NOT change task semantics or silently weaken requested constraints.
7. Cancellation, timeout, provider failure, and cleanup are first-class lifecycle outcomes.
8. Worker output is untrusted data. Verification and policy decisions MUST occur outside the worker.
9. Credentials MUST be task-scoped, short-lived, least-privilege, revocable where supported, and absent by default.
10. The interface MUST be idempotent where retries are expected and MUST expose enough state to reconcile ambiguous network failures.

## 2. Trust domains and actors

- **Orchestrator:** DeleGATE component that creates a task and requests execution.
- **Policy Engine:** deterministic authority that approves or denies the exact task, effects, and resource/network/credential envelope.
- **Execution Broker:** trusted service that authenticates callers, validates the approved request, allocates environments, enforces lifecycle and collects evidence/artifacts.
- **Provider Adapter:** broker-side implementation for one execution substrate. It is trusted infrastructure code, not worker code.
- **Execution Environment:** disposable isolated environment allocated to one job. Its isolation properties are provider-specific and must be evidenced.
- **Worker:** untrusted agent/process executing the task.
- **Workspace Service:** supplies an immutable input snapshot and receives bounded output artifacts.
- **Credential Broker:** trusted service that issues narrowly scoped credential grants; secrets are never embedded in the Job Specification.
- **Verifier:** independent trusted component that evaluates outputs outside the worker environment.
- **Evidence Registry/Audit Log:** append-only record of decisions, lifecycle transitions, effective configuration and evidence references.

The broker and provider adapter are trusted computing base components. The worker, its logs, its reported status, and all returned files are untrusted.

## 3. Job Specification

A Job Specification is immutable after submission. Any change to task, effects, resource limits, network policy, credentials, workspace snapshot, or verification requirements creates a new specification and digest.

Required logical fields:

| Field | Meaning / rule |
|---|---|
| `schema_version` | Contract schema version; unsupported versions are rejected |
| `job_id` | Caller-generated unique opaque identifier |
| `idempotency_key` | Stable retry key scoped to authenticated caller; principal is transport-derived |
| `retry_policy` | Immutable bounded retry policy; default is one attempt and no retries |
| `task` | Objective, bounded instructions, expected outputs and acceptance criteria |
| `worker_profile` | Agent family/version reference and declared execution requirements; not authority |
| `workspace` | Immutable input snapshot reference and digest; never a host path |
| `effects` | Explicit allowed side effects, default empty |
| `resources` | Mandatory hard ceilings and wall-clock deadline |
| `network` | Explicit egress policy; default deny |
| `credentials` | References to approved grants, default empty; never secret values |
| `artifacts` | Output allowlist, count/size limits and retention policy |
| `verification` | Required independent checks and verifier policy reference |
| `policy` | Decision ID, policy version, approval scope and expiry |
| `provenance` | Requester identity, creation time, correlation ID |

### 3.1 Resource envelope

The logical resource envelope MUST support hard limits for:
- CPU quota or equivalent compute budget;
- memory;
- process/thread count;
- writable disk and total artifact bytes;
- wall-clock runtime;
- optional GPU, bandwidth and provider-specific billable units.

All six base limits are required for real dispatch. Missing, unlimited, silently rounded-up, or unenforceable limits are rejected. Units: CPU milli-vCPU (1000 = 1 vCPU); memory/disk/artifact/egress bytes; PID integer; wall time seconds from broker-confirmed worker start. Optional GPU is whole allocation units; bandwidth is bytes/second; cost is integer microunits plus ISO 4217 currency. Adapters MUST evidence exact enforcement mapping.

### 3.2 Effects and network

Effects are explicit capabilities, not free-form shell permissions. Empty effects and deny-all egress are defaults. Allow-list destinations are exact lowercase IDNA2008 A-label hostnames or single canonical IP literals (no wildcard, suffix matching or CIDR); PEBC 0.1.0-draft permits TCP only and ports are explicit. HTTP and HTTPS application protocols are TCP-only. UDP, QUIC/HTTP/3 and other datagram transports are rejected by the v0.1.0-draft schema and admission path. Any future UDP support requires a separately versioned contract/schema revision, explicit policy approval, and an independently evidenced enforcing gateway profile.

**Normative egress requirements:**

1. Worker egress MUST be denied at a network enforcement point outside the worker trust domain. The only baseline worker outbound path is a separately administered, application-aware Egress Gateway. A worker-local proxy/sidecar or proxy environment variables are not a security boundary.
2. The gateway MUST authenticate a job-scoped egress identity and authorize the exact tuple (job, destination, transport, port, application protocol) at connection time.
3. Only the gateway may resolve external names. It MUST query A and AAAA, follow CNAME with loop/bounds checks (maximum eight hops and 64 terminal A/AAAA addresses per resolution), validate every terminal address, and reject the entire result if any address is prohibited. NODATA for one family is acceptable only if the other yields a permitted address; timeout, SERVFAIL, incomplete answers or ambiguity fail closed.
4. The gateway MUST connect only to an exact validated address from that resolution result. It MUST NOT perform an unchecked second lookup between validation and socket connection. Every new connection, retry, fallback, Happy-Eyeballs candidate and redirect hop is re-authorized and pinned.
5. Hostnames MUST be normalized using IDNA2008 to lowercase ASCII A-label form. IP literals MUST use strict parsing; ambiguous legacy numeric forms, IPv4-mapped IPv6 and scoped IPv6 are rejected.
6. Address classification MUST use versioned IANA IPv4/IPv6 Special-Purpose Address Registry data plus deployment-specific deny routes. Only permitted globally reachable unicast destinations may be used. Loopback, private/shared, link-local, ULA, multicast, unspecified, reserved, documentation, benchmarking, metadata, host, broker, control-plane and other non-globally-reachable destinations are denied.
7. NAT64 or other translation is disabled unless the provider can enforce policy against the effective post-translation destination as well as the pre-translation address.
8. HTTP redirect following is gateway-controlled. Every hop is parsed and revalidated; HTTPS downgrade, malformed/unsupported schemes and more than five hops are denied. Non-safe methods are not automatically replayed.
9. CONNECT is allowed only for an explicit host:port tuple; arbitrary ports, proxy chaining and direct worker tunnels are denied. For hostname TLS CONNECT, visible SNI MUST match CONNECT authority; ECH/missing SNI is denied in the baseline unless an equivalent reviewed profile exists.
10. Direct worker DNS, DoT, UDP, QUIC/HTTP/3, ICMP and raw IP are denied in the baseline. DoH cannot be used as an alternate resolver channel; HTTPS to an explicitly allowlisted service remains scoped to that service.
11. A pass-through HTTPS CONNECT tunnel enforces CONNECT authority, pinned address and port but cannot inspect encrypted inner HTTP Host/path/body. Exact inner authority/path enforcement requires a separately reviewed TLS-terminating gateway or dedicated endpoint.
12. Missing/unknown policy, resolver uncertainty, stale evidence, gateway failure or unenforceable controls fail closed. No direct-connect fallback is permitted.

The detailed decision, trust boundaries, failure semantics and conformance mapping are maintained in the Acceptance Package network security decision and accepted ADR-0004. These are design requirements, not evidence that a provider currently enforces them.

The specification MUST NOT contain generic privileged flags, arbitrary host paths, raw provider arguments, arbitrary mount definitions, or an unrestricted network mode. A provider adapter maps approved logical capabilities to substrate-specific controls and rejects unsupported mappings.

### 3.3 Credentials

A credential reference identifies a grant, not its secret. A grant binds:
- subject/job identity;
- allowed audience/service and operation scope;
- expiry and maximum lifetime;
- use limits where supported;
- revocation handle and audit reference.

Each grant MUST bind subject job ID, audience, operation scope, expiry, maximum lifetime and opaque revocation reference. Secrets MUST be delivered only through a trusted brokered channel at execution time. They MUST NOT appear in logs, job status, artifacts, environment dumps, or evidence payloads. No ambient developer credentials, SSH agent forwarding, cloud instance identity, or metadata access is allowed by default.

## 4. Worker identity and trust model

The broker authenticates the calling control-plane principal independently of any worker-supplied identity. It assigns an unguessable execution identity and binds it to the job, environment, provider, and lifecycle lease.

Worker identity is an attested or broker-issued runtime identity where the provider supports it. A worker's self-reported name, PID, hostname, environment variables, or claims of isolation are not proof. Identity evidence must state its source and assurance level.

A worker MUST NOT:
- access another job's workspace, credentials, artifacts, or control channel;
- call provider control APIs;
- alter its own policy decision or resource envelope;
- mint or extend its identity/lease;
- forge provider evidence.

Isolation between jobs is required unless an explicitly reviewed multi-tenant profile defines and verifies a stronger sharing model. Default is one disposable environment per job.

## 5. Lifecycle API

The following is a logical API, not a transport binding. HTTP, gRPC, message queues or an in-process interface may implement it.

| Operation | Purpose | Required semantics |
|---|---|---|
| `submit_job(spec)` | Request execution | Authenticate, validate schema/policy, enforce idempotency, return stable job reference or typed rejection |
| `get_job(job_id, request_id)` | Read state | Return principal-scoped authoritative broker state, attempt history, timestamps, lease and evidence references; no secrets |
| `cancel_job(job_id, reason, request_id)` | Request cancellation | Idempotent for (principal, job, operation, request ID); same body replays, changed body conflicts; acknowledge separately from termination |
| `renew_lease(job_id, attempt_id, lease_token, renewal_id, requested_duration)` | Renew bounded attempt lease | Authenticated principal and active attempt must match; broker clamps duration; duplicate renewal ID returns original result |
| `record_heartbeat(job_id, attempt_id, monitor_epoch, sequence, health)` | Record trusted provider heartbeat | Authenticated provider monitor only; monotonic sequence; worker self-report is not authoritative |
| `collect_artifacts(job_id, request_id)` | Retrieve outputs | Principal-scoped; request_id is required and bound to the canonical request body; return immutable attempt-bound manifest and bounded content references after broker validation |
| `close_job(job_id, reason, request_id)` | Finalize and release | Idempotent for (principal, job, operation, request ID); revoke grants, terminate environment and trigger cleanup |
| `get_capabilities()` | Discover provider support | Return versioned, evidence-backed capability declarations, not marketing claims |

The broker MUST NOT expose generic `exec`, arbitrary Docker API passthrough, arbitrary VM configuration, or raw provider credentials to the orchestrator or worker. Any future diagnostic operation must be separately authenticated, read-only by default, and explicitly scoped.

## 6. Lifecycle semantics

A Job is the immutable caller-visible request. An Attempt is one concrete provider execution. A Job may have sequential Attempts but MUST NOT have overlapping attempts.

### 6.1 Idempotency and principal binding
- Authenticated principal identity comes from the transport/session, never caller-controlled provenance.requester_id.
- Uniqueness namespace is the exact pair (authenticated_principal_id, idempotency_key). Keys are opaque and case-sensitive after strict UTF-8 validation; no trimming or Unicode normalization.
- First admission atomically binds the pair to (job_id, canonical_spec_digest) before provisioning.
- Replay by the same principal with the same key, job ID and digest returns the original job/current state and MUST NOT start another attempt.
- Same principal/key with changed job ID or digest returns IDEMPOTENCY_CONFLICT and leaves the original unchanged. Different principals have independent namespaces.
- Timeout after admission is ambiguous. Reconcile with authenticated get_job or retry the exact request; never mint a new key to force another execution.
- Retain the binding while the job, attempts, artifacts or audit records remain addressable.

### 6.2 Attempt identity and retries
- attempt_id is broker-generated, globally unique and immutable; attempt_number starts at 1 and increases monotonically. A restart/relaunch is a new attempt.
- Each attempt binds the immutable spec digest, provider/environment identity, timestamps, terminal outcome, termination evidence, artifacts and cleanup result.
- Attempts for one job are serialized. Attempt N+1 MUST NOT be provisioned until N is confirmed terminated, credentials are revoked and cleanup is confirmed.
- Immutable retry_policy contains max_attempts (1..5), retryable failure-code allowlist, initial/max delay and multiplier in thousandths. Default is one attempt and no retry.
- Retry requires an allowlisted failure, remaining attempt budget, unexpired job deadline, policy re-approval of the same spec digest, confirmed termination, credential revocation and successful prior-attempt cleanup.
- Never retry auth/authz/schema/policy failures, unsupported requirements, isolation/evidence failures, cancellation, idempotency conflict, ambiguous outcome, unconfirmed termination, cleanup or credential-revocation failures. Timeout is retryable only if explicitly allowlisted and termination is confirmed.
- Backoff is deterministic: min(initial * (multiplier_milli / 1000)^(attempt_number-1), max), multiplier in milli-units, rounded up to whole seconds. No implicit jitter in v0.1.0.
- Retries preserve job_id, idempotency_key and spec_digest but create a new attempt_id. Prior attempt records, artifacts and evidence remain immutable.

### 6.3 Lease, failover fencing and heartbeat
- Broker issues a fresh cryptographically random attempt-bound lease token at readiness; it contains at least 256 bits of entropy and only a verifier/hash is persisted. It is never logged, returned in status, exposed to the worker or included in artifacts.
- A process-local monotonic clock is valid only inside that process lifetime. It MUST NOT be treated as a transferable absolute lease clock after broker restart or failover.
- Lease authority MUST be a linearizable/quorum-backed durable record with a strictly increasing broker_epoch and per-job lease_generation. Leadership acquisition increments broker_epoch atomically; attempt/renewal mutation commits compare-and-swap against the current epoch and state version.
- Every provider-side mutating command (create/start/renew/cancel/collect/cleanup) carries an authenticated fencing tuple: broker_epoch, job_id, attempt_id, lease_generation, operation_id and immutable spec digest. The provider adapter MUST persist and enforce the highest accepted epoch/generation, rejecting stale commands. Merely logging a fencing token is insufficient.
- A broker that cannot reach the authoritative quorum MUST NOT admit work, renew leases, schedule attempts or issue provider mutations. Cached state is stale/read-only. It cannot infer lease expiry or worker termination from its local clock.
- After failover, the new leader MUST reconcile every non-terminal attempt with the provider before resuming it. It MUST fence the old epoch and confirm the old attempt terminated before creating a replacement attempt. If the provider cannot prove the old attempt is fenced/terminated, quarantine and block retry.
- UTC timestamps are audit/display only. Wall-clock jumps MUST NOT extend lease or deadline. Use provider/store authoritative lease TTL and monotonic local timers only as conservative scheduling aids; on timer uncertainty fail closed.
- The provider-side resource must check fencing on each state-changing operation. A fencing token that is merely logged or attached but not enforced is not a control.

**Renewal idempotency:** Renewal key is (authenticated principal, job, attempt, renewal ID), bound to a canonical request digest. Same key and same digest returns the original outcome; same key with changed token/duration/attempt returns IDEMPOTENCY_CONFLICT. An old generation is rejected after rotation.

**Heartbeat:** Heartbeats are authenticated provider-monitor observations, not worker claims. Monitor identity is bound to provider instance, job, attempt and broker-issued monitor_epoch. Sequence is monotonic within that epoch. Same epoch/sequence and same payload digest is duplicate-idempotent; same sequence with a different digest is a conflict; lower sequence or stale monitor_epoch is rejected. Gaps are audited. Heartbeat receipt/sequence is not lease renewal and never proves termination. Missing heartbeat triggers suspect state and reconciliation only.

### 6.4 Cancellation/retry arbitration and state transitions
Job states: accepted, provisioning, ready, running, retry_wait, cancelling, collecting, and terminal completed, rejected, failed, cancelled, timed_out, cleanup_failed. cancelling is non-terminal.
- accepted means admission and durable idempotency binding completed; it does not mean isolation verified.
- ready requires mandatory pre-start gates. Attempt identity and lease are created before worker launch.
- running begins only after provider-confirmed launch.
- retry_wait means no active worker and a retry is scheduled; return to provisioning only after prior-attempt cleanup gates pass.
- Cancellation is idempotent, stops future retries immediately and asks the provider to terminate the active attempt.
- Retry scheduling and cancellation are serialized by one durable compare-and-swap on job state_version plus cancellation_generation. A retry transition from retry_wait to provisioning and a cancellation transition to cancelling cannot both win the same version.
- If cancellation wins, unsent retry outbox entries are fenced and cannot start. If retry provisioning wins first, cancellation must discover that exact in-flight attempt, prevent subsequent starts with a higher cancellation_generation and terminate/reconcile it. The job remains cancelling until the attempt is confirmed terminated.
- Every provider command carries the job's current cancellation_generation. The adapter rejects stale start commands after observing a higher generation. Outbox delivery is at-least-once; provider side effects MUST be idempotent by operation_id/attempt_id.
- Cancellation acknowledgement means request accepted only. cancelled requires authoritative termination confirmation, credential revocation and successful cleanup. Until then remain cancelling, expose CANCEL_UNCONFIRMED, quarantine and reconcile.
- timed_out likewise requires confirmed termination and cleanup. Deadline expiry initiates termination; it does not establish termination.
- completed requires termination, bounded artifact collection, required independent verification, credential revocation and successful cleanup.
- failed requires confirmed failure and successful cleanup when no retry remains. Cleanup failure yields cleanup_failed.
- cleanup_failed is terminal for caller workflow but remains an active security incident: quarantine, revoke credentials or record revocation failure, alert and suspend admission as policy requires.
- State transitions are broker-authoritative, append-only and compare-and-swap protected by monotonic state_version and cancellation_generation. Stale callbacks from old attempts cannot mutate the active attempt or terminal job.
- Terminal states are immutable. Reopening requires a new job ID and idempotency key.

Permitted transitions:
- accepted → provisioning → ready → running → collecting → completed
- running → retry_wait → provisioning, only after termination, revocation and cleanup gates pass
- accepted/provisioning/ready/running/retry_wait/collecting → cancelling → cancelled, only after required termination and cleanup; pre-start cancellation may skip provider termination but not cleanup
- provisioning/ready/running/collecting → failed or timed_out only after termination and cleanup confirmation; retry_wait → timed_out is allowed after deadline expiry and cleanup when no attempt is active; cleanup failure yields cleanup_failed

### 6.5 Provider-side submit idempotency, termination proof, close and reconciliation
- Admission commits the idempotency binding, attempt record and provider-operation outbox intent atomically before asynchronous provider calls. The outbox may deliver more than once.
- attempt_id is the provider create/start idempotency key and stable external correlation label. A repeat create/start for the same attempt_id and request digest returns/reconciles the same provider resource; changed request digest is a conflict.
- After broker crash or lost response, reconcile by attempt_id/operation_id against provider-authoritative state before retrying the same operation. Never allocate a new attempt merely because the response was lost.
- If the provider offers neither idempotent create/start nor authoritative lookup by stable attempt identity, at-most-one provider side effect cannot be guaranteed; that provider is not eligible for real dispatch and the attempt remains quarantined on ambiguous outcome.

**Termination proof contract:**
- Distinguish cancellation_requested, termination_pending, termination_confirmed and termination_unconfirmed. A request accepted, a signal sent, guest shutdown request, missing heartbeat, API HTTP 202/Accepted, timeout or absence from an eventually consistent list is not termination proof.
- Confirmation is bound to exact job_id, attempt_id, provider_id, provider_resource_id, provider_resource_generation, termination_operation_id, spec/configuration fingerprint, source identity, observation time and evidence reference.
- Provider evidence must assert that the attempt's worker process tree is no longer executable and the execution resource is stopped/destroyed or irreversibly fenced against restart, according to a documented provider consistency/attestation profile. Resource generation prevents a reused name/ID from satisfying a stale proof.
- If a provider API is eventually consistent, one negative read is insufficient. The provider profile must define and evidence its consistency horizon and confirmation procedure, or produce an authenticated signed terminal attestation. If neither is available, termination remains unconfirmed and the attempt stays quarantined.
- A new attempt, terminal cancelled/failed/timed_out/completed state, resource reuse or credential-bearing artifact collection MUST NOT proceed until required termination evidence is current and attempt-bound.

## 7. Workspace and artifact contract

Inputs are immutable snapshots addressed by content digest and access-controlled reference. A provider receives only the declared snapshot, not an arbitrary host path or the caller's live filesystem.

Outputs are written to a dedicated bounded artifact area. The broker returns a manifest containing:
- artifact identifier and relative logical path;
- media type (untrusted hint);
- byte size and cryptographic digest;
- producing job/attempt identity;
- collection timestamp and provenance;
- policy/allowlist decision.

Reject path traversal, absolute paths, symlinks escaping the artifact root, device files, sockets, unexpected hard links, excessive file counts, oversized files and undeclared outputs. Preserve raw bytes as untrusted; do not automatically execute, import, render as trusted HTML, or apply patches. Independent verification occurs after collection.

## 8. Evidence and capability discovery

Evidence is distinct from configuration declarations. Each evidence record MUST include:
- evidence ID, schema version and evidence type;
- subject (provider, environment, job, control);
- source and collection method;
- collection timestamp and expiry (RFC 3339 UTC `Z`; ordering/expiry/clock-skew are semantic checks);
- configuration fingerprint and relevant image/runtime/kernel/policy component digests;
- assurance level: Declared, Observed, Inferred, Verified, Unknown or Contradicted;
- result, limitations, and failure details;
- signer/attestation identity where available.

Only current, relevant, policy-accepted Verified evidence can satisfy a mandatory isolation gate. A provider's `get_capabilities()` response is a declaration until independently corroborated. Missing evidence is Unknown, not false and not true. Any material drift invalidates affected evidence.

Evidence MUST cover effective identity, namespace/VM boundary, filesystem, network, resource ceilings, credential exposure, control-plane separation, lifecycle/termination and artifact handling. The required set is threat-model-specific and versioned.

## 9. Errors and failure handling

Typed error categories:
- `AUTHENTICATION_FAILED`, `AUTHORIZATION_DENIED`, `POLICY_REJECTED`;
- `INVALID_SPEC`, `UNSUPPORTED_SCHEMA`, `UNSUPPORTED_REQUIREMENT`;
- `CAPABILITY_UNKNOWN`, `EVIDENCE_MISSING`, `EVIDENCE_STALE`, `EVIDENCE_CONTRADICTED`;
- `QUOTA_EXCEEDED`, `PROVIDER_UNAVAILABLE`, `PROVISION_FAILED`;
- `START_FAILED`, `WORKER_FAILED`, `DEADLINE_EXCEEDED`;
- `CANCEL_UNCONFIRMED`, `ARTIFACT_REJECTED`, `COLLECTION_FAILED`;
- `CLEANUP_FAILED`, `INTERNAL_ERROR`.
- Lifecycle concurrency/fencing outcomes: `NO_QUORUM`, `STALE_EPOCH`, `FUTURE_EPOCH`, `STALE_STATE_VERSION`, `STALE_LEASE_GENERATION`, `STALE_CANCELLATION_GENERATION`, `LEASE_EXPIRED`, `LEASE_REQUIRED`, `LEASE_LIMIT_REACHED`, `HEARTBEAT_CONFLICT`, `STALE_HEARTBEAT`, `STALE_MONITOR_EPOCH`, `PROVIDER_IDENTITY_MISMATCH`, `TERMINAL_STATE`, `RETRY_NOT_ELIGIBLE`, and `UNKNOWN_ATTEMPT`.

Errors expose a stable code, retryability, correlation ID and safe diagnostic summary. The JSON Schema problem-code enum is the public wire vocabulary; implementation-only diagnostics (for example test-harness `UNKNOWN_VECTOR`) MUST NOT be serialized as public errors. They MUST NOT disclose secrets, host paths, provider credentials or sensitive infrastructure details.

Retries follow §6.2 and never resolve ambiguous submit/termination outcomes. A timeout or transport failure must be reconciled via `get_job` before resubmission. Cleanup is attempted on every terminal path. If termination or cleanup cannot be confirmed, quarantine the environment, revoke credentials, raise an alert, record evidence, and fail closed for further dispatch according to policy.

## 10. Audit, observability and retention

Record authenticated caller, policy decision, specification digest, provider/adapter version, state transitions, lease changes, credential grant IDs (never values), effective configuration fingerprint, evidence references, artifact manifest digest, cancellation and cleanup outcomes.

Audit records are append-only and tamper-evident to the extent supported by the deployment. Logs are size-limited, redacted and treated as untrusted. Retention and deletion are policy-defined; secret values and unnecessary personal data are prohibited.

## 11. Provider conformance

A provider adapter is conformant only if it:
1. Implements required lifecycle semantics and idempotency.
2. Rejects unsupported requirements rather than silently weakening them.
3. Enforces hard resource and time ceilings.
4. Keeps control-plane credentials and worker data-plane identity separate.
5. Prevents worker access to host/provider control APIs.
6. Provides immutable workspace input and bounded artifact output.
7. Provides current evidence for every mandatory control.
8. Confirms termination and cleanup or reports/quarantines failure.
9. Passes contract tests, failure-injection tests and a separately authorized isolation qualification plan.

Conformance is versioned and scoped to a specific provider configuration and threat model. Passing API contract tests does not establish sandbox security.

## 12. Versioning and compatibility

The contract uses explicit schema versions. Additive optional fields may be introduced in a minor revision only if old implementations safely reject unknown security-critical semantics. Any change to default permissions, lifecycle guarantees, evidence meaning, identity or resource enforcement requires a major version and renewed review. Providers advertise supported versions and capabilities; negotiation must never silently downgrade a security requirement.

## 13. Open decisions before implementation

- Transport and authentication mechanism between control plane and broker.
- Concrete quorum-store, leader-election, provider-fencing implementation and monitor-identity lifecycle under network partitions. The normative fail-closed invariant is defined in §6.3; its production implementation profile remains open.
- Minimum attestation assurance and trusted measurement roots.
- Artifact scanning and patch-application boundary.
- Credential delivery protocol and revocation guarantees.
- Whether a VM/microVM provider is the first production target.
- The concrete gateway/firewall implementation and deployment topology; ADR-0004 defines required behavior but does not select or qualify a provider.

The 0.1.0-draft schema proposes the units, UTC `Z` timestamps, exact-host/IP egress model and job-bound credential grant fields above. These remain reviewable draft choices; schema checks do not replace semantic expiry, DNS, policy or provider-enforcement checks.
- Contract test vectors and provider qualification criteria.

## 14. Current project gate

This is a design contract only. No broker service, provider adapter, real worker, container, VM, canary or escape test is implemented or authorized by this document. The existing deterministic mock remains the only permitted execution path. Real dispatch remains denied.

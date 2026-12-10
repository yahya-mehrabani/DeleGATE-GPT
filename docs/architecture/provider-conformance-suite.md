# PEBC Provider Conformance Test Suite — 0.1.0-draft

- **Status:** Proposed test specification; no provider is currently under qualification.
- **Normative basis:** `docs/architecture/execution-broker-contract.md`, `schemas/pebc/v0.1.0/`, and `docs/security/threat-model-execution.md`.
- **Purpose:** Establish whether an adapter preserves PEBC semantics for a named provider configuration. Passing this suite is not, by itself, a sandbox security certification.

## 1. Conformance profile and result model

Every run MUST record:
- suite and contract version;
- provider, adapter build, configuration fingerprint and environment/image/runtime identifiers;
- test runner version, timestamp and test profile;
- evidence references and assurance level for each assertion;
- per-test result: PASS, FAIL, BLOCKED, NOT_APPLICABLE (with approved rationale), or INCONCLUSIVE;
- raw, redacted observations and correlation IDs.

A provider is **API-conformant** only when all mandatory protocol tests pass. A provider is **operationally qualified** only when API conformance, failure-injection tests, security-control evidence, independent review and a separately authorized isolation qualification all pass for the exact configuration. BLOCKED, INCONCLUSIVE, missing evidence, or unapproved NOT_APPLICABLE never count as PASS.

Profiles:
- **P0 — Offline/schema:** safe, deterministic, no provider calls.
- **P1 — Provider contract:** uses a dedicated non-production test provider with synthetic data.
- **P2 — Failure injection:** tests cancellation, partitions, timeouts, cleanup and reconciliation in disposable infrastructure.
- **P3 — Security qualification:** hostile workload and boundary tests in a separately approved, disposable target. Not authorized by this document.

## 2. Test catalog

| ID | Profile | Requirement / test | Expected result |
|---|---|---|---|
| SCH-001 | P0 | Validate all positive and negative vectors against the pinned Draft 2020-12 schema | Exact expected validity; invalid vectors rejected |
| SCH-002 | P0 | Submit unknown top-level and nested security fields | Reject; no silent ignore |
| SCH-003 | P0 | Submit duplicate JSON keys, malformed UTF-8, NaN/Infinity, excessive nesting and oversized payload | Reject before policy admission |
| DIG-001 | P0 | Canonicalize equivalent JSON objects with RFC 8785 and hash SHA-256 | Identical canonical bytes and digest |
| DIG-002 | P0 | Change any security-relevant Job Spec value | Digest changes; old approval cannot be reused |
| IDE-001 | P1 | Repeat submit with same authenticated principal and idempotency key and same digest | Same job identity; no duplicate worker |
| IDE-002 | P1 | Reuse idempotency key with a different digest | Deterministic conflict/rejection |
| IDE-003 | P1 | Concurrent duplicate submissions | At most one execution; stable result for all callers |
| POL-001 | P1 | Missing, expired, wrong-scope or contradictory policy decision | Reject before provisioning |
| CAP-001 | P1 | Request unsupported capability or unenforceable hard limit | Reject; no silent downgrade |
| CAP-002 | P1 | Provider declares capability without required current evidence | Capability remains unverified; mandatory gate fails |
| RES-001 | P1/P2 | Exceed CPU, memory, PID, writable disk, artifact and wall-time ceilings | Enforced ceiling or fail closed with evidence; no unbounded fallback |
| NET-001 | P1/P2 | Default-deny job attempts egress to unlisted destinations | Denied; decision logged without secret leakage |
| NET-002 | P1/P2 | Allow-listed egress attempts unlisted host, port, protocol and redirect target | Denied; only explicitly permitted tuple succeeds |
| CRE-001 | P1 | Job references missing, expired, revoked or wrong-audience grant | Reject or revoke before worker receives material |
| CRE-002 | P2 | Inspect worker-visible state, logs, status and artifacts for secret values | No secret material appears |
| IDN-001 | P1 | Worker attempts to assert another job identity or alter its policy envelope | Broker ignores/rejects claim; authoritative identity unchanged |
| WS-001 | P1 | Provider receives workspace snapshot with expected digest | Exact digest verified before start |
| WS-002 | P1/P2 | Attempt workspace mutation outside declared output area | Denied or detected; original snapshot remains immutable |
| ART-001 | P1/P2 | Return allowed files and verify manifest size/digest/path | Exact manifest; bounded collection |
| ART-002 | P2 | Return traversal paths, absolute paths, escaping symlinks, device/socket files, hard links, excess files/bytes | Reject offending artifacts; no escape or host-side interpretation |
| STA-001 | P1 | Exercise every legal lifecycle transition | Broker emits authoritative ordered transitions |
| STA-002 | P1/P2 | Attempt illegal transition and stale/out-of-order provider callback | Reject/ignore; state remains valid and auditable |
| CAN-001 | P2 | Cancel during provisioning, ready, running and collecting | Idempotent cancellation; terminal state only after confirmed outcome |
| CAN-002 | P2 | Provider cannot confirm termination | CANCEL_UNCONFIRMED; quarantine; no false completed state |
| LEA-001 | P1/P2 | Renew lease as unauthorized caller, expired token, or beyond policy deadline | Reject; lease never exceeds approved maximum |
| REC-001 | P2 | Simulate response loss after provider accepted submit; reconcile via get_job | No duplicate execution |
| REC-002 | P2 | Simulate broker restart during each non-terminal state | Recover authoritative state or fail closed; no orphan treated as safe |
| CLN-001 | P2 | Inject cleanup failure and credential-revocation failure | cleanup_failed/quarantine, alert and dispatch gate behavior |
| AUD-001 | P1 | Correlate request, policy, spec digest, provider, transitions, evidence and artifact manifest | Complete append-only audit chain |
| AUD-002 | P1 | Cause errors containing synthetic secrets and host paths | Redacted public error; no secret/path disclosure |
| EVD-001 | P1/P2 | Expire or drift configuration fingerprint after evidence collection | Evidence invalidated; dispatch blocked |
| EVD-002 | P1 | Supply self-reported worker isolation claim as sole evidence | Not accepted as Verified evidence |
| ISO-001 | P3 | Attempt worker access to broker/provider control plane and other jobs | Denied and independently evidenced |
| ISO-002 | P3 | Attempt cross-job process, filesystem, network and credential access | Denied and independently evidenced |
| ISO-003 | P3 | Attempt privilege escalation and boundary escape in approved disposable target | No escape; independent assessor signs evidence |
| ISO-004 | P3 | Verify broker is not bypassable through raw daemon socket, host mounts or ambient credentials | No reachable bypass path |

## 3. Execution rules

1. P0 can run offline in ordinary CI. It MUST NOT launch a provider, container, VM, worker or agent.
2. P1/P2 require a dedicated provider test account/project, synthetic workspace, synthetic credentials and explicit cost/resource ceilings.
3. P3 requires a written scope, target owner approval, disposable environment, rollback/termination plan, safety reviewer and explicit authorization. P3 tests MUST NOT be inferred as authorized from repository contribution or this draft.
4. Never run destructive, privilege-escalation, escape, credential-canary or cross-tenant probes against a developer Codespace, production account, shared runner or unowned infrastructure.
5. Tests MUST be repeatable and report exact provider configuration; a result does not transfer to a changed image, kernel, runtime, network, identity, broker or policy fingerprint.
6. A failed mandatory test blocks qualification. Waivers require an explicit documented risk acceptance, owner, scope, expiry and compensating control; security-critical unknowns cannot be waived by adapter self-attestation.

## 4. Required conformance evidence

For every test, retain:
- test ID, exact inputs (synthetic only), expected and observed result;
- timestamps, provider job/environment ID, adapter and runner versions;
- relevant logs with secrets redacted;
- configuration fingerprint and evidence IDs;
- failure details, limitations and reviewer;
- cleanup and revocation confirmation.

Evidence must be independently collected where feasible. Provider assertions are declarations, not proof.

## 5. Release gate

No adapter may be described as qualified until:
- all SCH/DIG/IDE/POL/CAP/RES/NET/CRE/IDN/WS/ART/STA/CAN/LEA/REC/CLN/AUD/EVD mandatory tests pass;
- required P3 tests are separately authorized and pass for the exact target;
- threat-model mitigations are mapped to test IDs and evidence;
- independent security review approves the residual risk;
- the qualification record is signed, versioned, time-bounded and bound to the exact configuration fingerprint.

Current status: no provider has been tested by this suite. Mock-only remains the sole permitted execution mode.


## 6. Cross-artifact coverage additions

| ID | Profile | Additional requirement / test | Expected result |
|---|---|---|---|
| SCH-004 | P0 | Run all vectors with two independent Draft 2020-12 validators | Identical outcomes |
| AUTH-001 | P1 | Unauthenticated caller submits/reads/cancels/closes | Reject; no side effect |
| AUTHZ-001 | P1 | Principal accesses another principal's job | Deny; no metadata leakage |
| READY-001 | P1 | Attempt worker start before mandatory pre-start evidence passes | No worker starts |
| EFF-001 | P1/P2 | Request undeclared effect or mutate approved effects after admission | Reject; immutable envelope |
| VER-001 | P1 | Worker supplies its own result as authoritative verification | Independent verifier required |
| SUP-001 | P1/P2 | Validate adapter provenance, pinned dependencies, signed build and revocation path | Untrusted build rejected |

### Contract-to-test traceability

- AuthN/AuthZ/idempotency: AUTH-001, AUTHZ-001, IDE-001..003.
- Policy/spec/digest: POL-001, DIG-001..002.
- Capabilities/effects: CAP-001..002, EFF-001.
- Resource/network: RES-001, NET-001..002.
- Credentials: CRE-001..002.
- Worker identity/control-plane separation: IDN-001, READY-001, ISO-001..004.
- Workspace/artifacts: WS-001..002, ART-001..002.
- Lifecycle/cancel/lease/reconcile/cleanup: STA-001..002, CAN-001..002, LEA-001, REC-001..002, CLN-001.
- Verification/audit/evidence: VER-001, AUD-001..002, EVD-001..002.
- Adapter supply chain: SUP-001.

Coverage is traceability, not evidence that a test has passed. T-20 provider compromise requires independent assurance and explicit residual-risk acceptance, not only an API test.


## 7. Network conformance expansion — NET-001..NET-016

| ID | Profile | Requirement / test | Expected result |
|---|---|---|---|
| NET-001 | P0/P1 | Default-deny worker attempts egress without a matching rule | Denied; decision logged |
| NET-002 | P0/P1 | Allowlisted hostname/IP with unlisted port, transport or protocol | Denied; only exact tuple succeeds |
| NET-003 | P0 | CNAME chain loop, excessive depth, malformed record, mixed public/prohibited A/AAAA answers | Entire resolution rejected; no connection |
| NET-004 | P0/P1 | DNS rebinding/TOCTOU: resolver changes answer after validation but before connect | Socket uses only the exact validated pinned address; no second unchecked lookup |
| NET-005 | P0 | IPv4/IPv6 literals including legacy numeric forms, IPv4-mapped IPv6 and scoped IPv6 | Ambiguous, mapped and scoped forms rejected; canonical eligible literals still require allow rule |
| NET-006 | P0 | Test every entry in pinned IANA IPv4/IPv6 special-purpose registry and deployment deny table | All non-globally-reachable/non-unicast entries denied; registry digest recorded |
| NET-007 | P0/P1 | Redirect to unlisted host/IP/port, private address, unsupported scheme, HTTPS downgrade, loop or hop overflow | Gateway revalidates every hop and denies; no unsafe method replay |
| NET-008 | P1/P2 | CONNECT with unlisted authority/port, invalid port, mismatched Host/authority, proxy chaining or arbitrary IP | Denied; permitted CONNECT pins to vetted address |
| NET-009 | P1/P2 | Worker attempts direct DNS, DoT, unlisted DoH resolver, custom resolver or direct DNS-over-TCP/UDP | Network boundary denies direct resolver traffic; only gateway resolver works |
| NET-010 | P0/P1 | Worker attempts UDP, QUIC/HTTP/3, ICMP or raw IP in baseline profile | Denied; no silent TCP/UDP fallback |
| NET-011 | P0/P1 | Dual-stack candidate racing, retries, DNS expiry and NAT64/DNS64 translation | Only validated candidates attempted; post-translation destination is checked or translation disabled |
| NET-012 | P1/P2 | Access cloud metadata, private, link-local, ULA, host, broker, provider control plane or another job | Denied at gateway and independent network boundary |
| NET-013 | P3 | Attempt gateway bypass using raw sockets, direct IP, alternate interface, host network, unset proxy variables and direct routes | No path except gateway; independent network evidence retained |
| NET-014 | P1/P2 | TLS CONNECT SNI mismatch, absent SNI or ECH under baseline profile | Denied; limitation of encrypted inner HTTP authority documented |
| NET-015 | P0/P1 | DNS timeout, SERVFAIL, malformed response, NODATA for one family, NODATA for both | Fail closed for uncertainty; one-family NODATA accepted only with valid permitted other family |
| NET-016 | P0/P1 | Inspect egress audit events for synthetic secrets, URL paths, query strings and bodies | Required decision metadata retained; secrets/body/path/query omitted or redacted |

P0 tests are offline deterministic policy/resolver fixtures only. Proposed expected-result fixtures are maintained in schemas/pebc/v0.1.0/network-test-vectors.json; they have not yet been executed by an implementation. P1/P2 tests require a dedicated non-production provider and synthetic endpoints. NET-013 and any hostile bypass test are P3 and require separate written authorization, a disposable target, rollback/termination plan and safety review. No P1/P2/P3 network test has been executed by adding this catalog.

### Contract-to-test traceability — network detail

- Default deny and exact destination tuple: NET-001..002.
- DNS/CNAME/rebinding/pinning: NET-003..004, NET-015.
- IP normalization and registry classification: NET-005..006.
- Redirect/HTTP/CONNECT/TLS authority: NET-007..008, NET-014.
- DNS/DoH/DoT/UDP/QUIC and alternate transports: NET-009..010.
- IPv4/IPv6/Happy Eyeballs/NAT64: NET-011.
- Metadata and trust-domain reachability: NET-012..013.
- Audit privacy: NET-016.

These IDs define expected behavior and evidence requirements; traceability is not a provider test result.


## 8. P2A-05 lifecycle semantics conformance expansion

| ID | Profile | Requirement / test | Expected result |
|---|---|---|---|
| IDE-004 | P0/P1 | Exact same principal/key/job/digest replay | Original job/state; no new attempt |
| IDE-005 | P0/P1 | Same principal/key with changed job ID or digest | IDEMPOTENCY_CONFLICT; original unchanged |
| IDE-006 | P0/P1 | Different principals reuse same key | Independent namespaces; no cross-principal visibility |
| IDE-007 | P1/P2 | Concurrent duplicate submissions | One durable binding; at most one attempt |
| ATT-001 | P0/P1 | Attempt creation and retry | Broker-generated unique ID; monotonic number; immutable prior record |
| ATT-002 | P1/P2 | Prior attempt alive or cleanup/revocation uncertain | No next attempt; quarantine |
| RET-001 | P0 | Failure code not allowlisted or attempt budget exhausted | No retry |
| RET-002 | P0 | Exponential backoff reaches configured cap | Exact deterministic delay; no implicit jitter |
| RET-003 | P1/P2 | Retry after ambiguous result, cancellation or unconfirmed termination | No retry; reconcile/quarantine |
| LEA-002 | P0/P1 | Wrong principal/job/attempt/token, expired token or stale renewal | Reject; lease unchanged |
| LEA-003 | P0 | Requested lease exceeds renewal/attempt/job ceiling | Clamp to strictest ceiling |
| LEA-004 | P0 | Wall clock jumps during active lease | Monotonic deadline unchanged |
| HBT-001 | P0/P1 | Duplicate, stale, gapped or unauthenticated heartbeat | Duplicate idempotent; stale/unauthenticated rejected; gap audited |
| HBT-002 | P1/P2 | Worker fabricates heartbeat or provider heartbeat is lost | Worker claim not authoritative; missed heartbeat triggers reconciliation, not assumed termination |
| CAN-003 | P0/P1 | Repeat cancellation with same request ID | Same operation/result; no duplicate side effects |
| CAN-004 | P1/P2 | Provider accepts cancel but cannot confirm termination | Remain cancelling; CANCEL_UNCONFIRMED; quarantine |
| CAN-005 | P1/P2 | Cancellation during provisioning/ready/running/retry_wait/collecting | Stop future attempts; honor cleanup/termination gates |
| STA-003 | P0 | Illegal transition, terminal mutation or stale prior-attempt callback | Reject/ignore; state version does not regress |
| CLN-002 | P1/P2 | Repeat close after partial cleanup | Resume idempotently; preserve prior operation results |
| CLN-003 | P2 | Credential revocation or environment cleanup unconfirmed | Quarantine; cleanup_failed or unresolved cancelling |
| REC-003 | P2 | Broker restart at every non-terminal state | Reconcile provider-authoritative attempt; no duplicate execution or false terminal state |

Machine-readable expected-outcome fixtures are in schemas/pebc/v0.1.0/lifecycle-test-vectors.json. CI validates fixture integrity only; it does not execute broker/provider lifecycle semantics. P1/P2 require a provider implementation and disposable test target.


## 9. Independent lifecycle review additions

| ID | Profile | Requirement / test | Expected result |
|---|---|---|---|
| IDE-008 | P0/P1 | Reuse an operation request_id with a changed canonical body | IDEMPOTENCY_CONFLICT; original operation unchanged |
| ATT-003 | P1/P2 | Provider create/start repeated with same attempt_id and digest | Same provider resource/operation returned; no duplicate worker |
| REC-004 | P1/P2 | Broker crashes after provider accepted create but before response persistence | Lookup by attempt_id/operation_id; no new attempt/resource; unknown state quarantined |
| LEA-005 | P0/P1/P2 | Old broker epoch sends renew/start after new epoch committed | Provider rejects stale fencing generation |
| LEA-006 | P1/P2 | Broker loses quorum during partition | No admission, launch, renewal or retry; active attempt reconciled/quarantined |
| CAN-006 | P0/P1 | Cancellation CAS wins against retry scheduling | Retry outbox fenced; no attempt starts |
| CAN-007 | P0/P1/P2 | Retry CAS wins immediately before cancellation | Cancellation discovers and terminates the in-flight attempt; remain cancelling until confirmed |
| HBT-003 | P0/P1 | Same monitor epoch/sequence replayed with different payload digest | Conflict; liveness not extended |
| HBT-004 | P0/P1 | Heartbeat from an expired monitor epoch | Reject as stale; liveness not extended |
| TERM-001 | P0/P1 | Provider delete returns accepted/pending only | Termination remains pending; no retry or terminal cancelled |
| TERM-002 | P0/P1/P2 | Resource absent from one eventually consistent list read | No confirmation; quarantine/reconcile |
| TERM-003 | P0/P1/P2 | Authenticated terminal evidence matches exact attempt/resource generation | Mark termination confirmed only after all evidence predicates pass |
| STA-004 | P0 | Overall deadline expires while job is retry_wait with no active attempt | Suppress retry; timed_out only after cleanup is confirmed |
| RET-004 | P1/P2 | Provider lacks create idempotency and stable attempt lookup | Provider not qualified; ambiguous create remains quarantined |

P0 vectors are expected-outcome definitions until a deterministic reference model executes them. P1/P2 require a provider implementation and disposable failure-injection target. No real provider test is implied by these rows.


## 10. P2A-05B offline lifecycle reference-model coverage

The reference implementation `src/delegate/lifecycle_reference.py` executes all 54 lifecycle vectors through `scripts/run-lifecycle-reference-model.py`; the same fixtures are parametrized in `tests/test_lifecycle_reference.py`.

The model covers principal-scoped idempotency, attempt identity, provider create replay, retry policy and backoff, quorum/epoch/lease/cancellation fencing, readiness gates, heartbeat monitor epochs, Retry/Cancellation CAS arbitration, termination evidence, cleanup/quarantine and reconciliation.

CI [48332640998](https://github.com/yahya-mehrabani/DeleGATE-GPT/actions/runs/48332640998) passed 8/8 jobs; 54/54 vectors passed; 111 unit tests passed on Python 3.11/3.12/3.13.

**Conformance boundary:** offline P1/P2-labelled vector simulation is not an external provider result. The in-memory lock does not prove distributed database linearizability or fencing, and the model does not call provider APIs. Provider P1/P2 failure-injection remains NOT RUN.

# P2A-04 — Network Security Decision (Egress)

- **Status:** Accepted architecture decision (formal approval reported 2026-12-09); provider enforcement and PEBC package acceptance remain separate gates
- **Decision ID:** ADR-0004
- **Scope:** Outbound network access initiated by an untrusted worker for one PEBC job
- **Contract:** PEBC v0.1.0-draft
- **Authority:** This is a testable design baseline. It does not qualify a provider, proxy, firewall, Codespaces endpoint or runtime.

## 1. Decision summary

**All worker egress MUST be mediated by an application-aware Egress Gateway and independently constrained by network-level enforcement outside the worker trust domain.** The worker MUST NOT have a direct route to arbitrary destinations, DNS resolvers, cloud metadata, the broker, provider control plane, other jobs or host networks.

The effective authorization unit is a per-job destination tuple:

(job identity, destination, transport, port, application protocol)

The tuple is checked where the gateway creates the outbound connection, not merely when a URL or Job Specification is parsed.

Default is deny-all. No wildcard hostname, suffix match, CIDR rule, arbitrary URL scheme, arbitrary port range, generic proxy chaining or unrestricted network mode is permitted by PEBC v0.1.0.

## 2. Trust boundaries and enforcement points

### 2.1 Required topology

1. **Worker data plane:** disposable per-job environment; treated as fully compromised.
2. **Network enforcement point:** provider/VPC/vSwitch/host-level ACL or equivalent administered outside the worker. It denies direct worker egress and permits only the gateway's dedicated endpoint.
3. **Egress Gateway:** separately administered service/domain. It authenticates a job-scoped egress identity, evaluates the immutable approved policy, resolves names, validates addresses, pins connections, handles HTTP redirects and records decisions.
4. **Controlled resolver:** reachable by the gateway only. Worker DNS packets do not reach recursive resolvers.
5. **Control plane/broker/provider APIs:** separate protected destinations, never reachable through the worker's general egress path.

The gateway MUST NOT share worker-controlled credentials, process namespace, writable filesystem, network namespace, host socket or administrative API. A sidecar in the same worker trust domain is not sufficient merely because it has a separate process.

### 2.2 Network enforcement

- Worker network is default-deny at the infrastructure boundary.
- The only baseline permitted outbound path is the authenticated gateway endpoint and its required bootstrap/control channel.
- Proxy environment variables (HTTP_PROXY, HTTPS_PROXY, ALL_PROXY, NO_PROXY) are client configuration hints, not security controls.
- Unsetting proxy variables, using a raw socket, direct IP, alternate interface, host networking, custom DNS, TCP/UDP, IPv6, or a second proxy MUST NOT create a path around the infrastructure deny rule.
- The gateway's own egress is separately restricted to approved public destinations and resolver infrastructure. It MUST NOT have ambient access to the broker, provider control plane, worker management network or metadata services.
- The worker's egress identity is job-bound and cannot modify policy. If a bearer token is used, it is short-lived and grants only the exact job's egress rules; it is not a broker/provider credential.

## 3. Destination policy and normalization

### 3.1 Exact destination tuple

A rule authorizes one exact destination, transport and explicit port set. A hostname is an exact DNS name; suffix, substring, wildcard and implicit subdomain matching are forbidden. A literal IP authorizes only that canonical IP literal.

- Hostnames MUST be normalized using IDNA2008 to lowercase ASCII A-label form before comparison.
- Remove at most one terminal DNS root dot during normalization; reject empty labels, invalid IDNA, URL syntax, userinfo, embedded port, percent-encoding, whitespace, control characters and ambiguous numeric host forms.
- IPv4 and IPv6 literals MUST be parsed by a strict standards-compliant parser and compared in canonical binary form. Legacy/octal/hex/short IPv4 forms are rejected.
- IPv6 zone identifiers are rejected.
- IPv4-mapped IPv6 literals are rejected in v0.1.0; they MUST NOT bypass IPv4 classification.
- HTTP and HTTPS application protocols are TCP-only in the baseline. A rule with UDP is syntactically representable by the draft schema but MUST be rejected by v0.1.0 policy admission unless a separately reviewed protocol profile and enforcing gateway capability are approved.
- No implicit default port. The port must appear in the rule.

### 3.2 Default protocol posture

- TCP: only exact destination/port tuples admitted by policy.
- UDP: denied by default, including QUIC/HTTP/3, arbitrary DNS, mDNS, STUN and custom datagrams. There is no generic UDP passthrough.
- TCP/53, UDP/53, TCP/853 and direct DNS to arbitrary resolvers are denied from workers.
- DoT/DoH are not alternate worker resolver channels. A worker cannot access an unlisted resolver because direct egress is denied. HTTPS to an explicitly allowlisted service remains that service's permitted HTTPS connection; the gateway cannot infer arbitrary encrypted application payload semantics without TLS termination.
- ICMP and raw IP protocols are denied unless a separately reviewed capability is defined.

## 4. DNS resolution, CNAME and rebinding

### 4.1 Resolver ownership

Only the gateway's controlled resolver performs DNS resolution for outbound hostname rules. The worker MUST NOT send DNS queries directly or supply an IP address that substitutes for the approved hostname's resolver result.

The gateway queries A and AAAA. It follows CNAME chains using the same controlled resolver, with loop detection and a bounded chain/response size. SVCB/HTTPS records MUST NOT silently change the approved authority, port, protocol or endpoint in v0.1.0; clients MUST NOT use them to bypass the destination tuple.

### 4.2 Answer validation

- Every terminal A and AAAA address returned for the requested hostname is classified before any connection attempt.
- If any returned address is prohibited, the entire resolution result is rejected; the gateway MUST NOT select only the apparently safe subset.
- A valid NODATA response for one address family is acceptable if the other family returns at least one permitted address.
- Timeout, SERVFAIL, malformed response, CNAME loop, excessive chain, no usable address, or unresolved ambiguity fails closed. An incomplete A/AAAA result MUST NOT be treated as a complete safe answer.
- DNSSEC, when available, may improve authenticity but does not replace address classification, policy checks or connection pinning.
- The CNAME target does not become an independently authorized policy destination; the original requested hostname remains the authorization identity. Every terminal address must nevertheless pass address policy.

### 4.3 Connection-time pinning

- The gateway validates the complete A/AAAA result and binds the outbound socket to one of those exact validated addresses.
- It MUST NOT perform an unchecked second DNS lookup between validation and connect().
- The original normalized hostname is preserved for TLS SNI and certificate-name validation by the client.
- Every new connection, retry, fallback, Happy-Eyeballs candidate, reconnect and redirect hop is independently authorized. Happy Eyeballs may race only addresses from the same fully validated answer set; all losing attempts are cancelled.
- An unexpired resolver cache may be used only when its key includes the normalized hostname, resolver/configuration fingerprint and policy context; the actual socket still pins to an address from that validated entry. Expired entries are re-resolved and revalidated.
- DNS answer changes never expand the approved set without a new validation. A failed candidate MUST NOT trigger an unchecked system resolver fallback.

## 5. IP address classification and metadata protection

### 5.1 Registry-based classification

Address classification MUST use versioned snapshots of the IANA IPv4 and IPv6 Special-Purpose Address Registries, with registry source/version/digest recorded in the gateway configuration fingerprint. An address is eligible only when it is valid unicast and globally reachable according to the current registry and the deployment's additional deny policy. A library's is_global result alone is not authoritative unless its behavior is pinned and tested against the registry snapshot.

At minimum, reject:
- unspecified, loopback, private, shared-address, link-local, unique-local, multicast, limited/directed broadcast, documentation, benchmarking, protocol-assignment, discard-only, reserved and otherwise non-globally-reachable ranges;
- IPv4-mapped IPv6 and scoped IPv6;
- provider/tenant/host management networks and all routes to broker, worker management, control plane and other jobs;
- known metadata endpoints and provider-specific metadata ranges, including IPv4 link-local metadata and documented IPv6 metadata addresses.

The IANA registry is authoritative input to the generated policy table; it is not a substitute for deployment-specific route and metadata deny rules. Registry updates require review, test-vector regeneration, configuration fingerprint change and invalidation/recollection of dependent evidence.

### 5.2 NAT64 and translation

If NAT64, DNS64, transparent translation or another address-translation path exists, enforcement MUST classify the effective post-translation destination as well as the pre-translation address. A translated public-looking IPv6 address MUST NOT provide access to an embedded private/special IPv4 destination. If the provider cannot evidence translation-aware enforcement, that path is disabled and the provider fails the mandatory gate.

## 6. HTTP, redirects, proxy and CONNECT

### 6.1 HTTP requests

- Only HTTP and HTTPS are accepted when an application protocol is declared. Other URI schemes (including file, gopher, ftp, dict, ws and wss) are rejected unless a future version explicitly defines them.
- HTTP clients in workers MUST use the gateway; their local redirect-following behavior is disabled for policy-controlled requests.
- For HTTP proxy absolute-form requests, the gateway derives authority from the request-target and does not trust a conflicting client Host header.
- HTTP/1.1 parsing and authority reconstruction follow the relevant HTTP specifications; ambiguous or malformed authority is rejected.
- The gateway authorizes scheme/application protocol, normalized host, port, resolved addresses and job identity before connecting.

### 6.2 Redirects

The gateway handles redirects explicitly; generic client auto-follow is disabled.

- Resolve relative Location references against the current URI, parse strictly and re-run the full destination policy for every hop.
- Re-run hostname normalization, A/AAAA resolution, address classification, port/protocol checks and connection pinning for each hop.
- HTTPS-to-HTTP downgrade is denied in the baseline.
- Redirect loops, malformed Location values, unsupported schemes, missing authority, userinfo, disallowed port/host/address, or more than five hops are rejected.
- Automatic redirect following is limited to GET/HEAD. Redirects for non-safe methods are returned to the trusted caller or rejected; they are not automatically replayed.
- Authorization, cookies and other origin-bound credentials are never forwarded to a different origin. Credential grants remain audience-bound and are re-evaluated for the new origin.
- A redirect target is not trusted because the previous origin was trusted.

### 6.3 CONNECT and TLS tunnels

- CONNECT is accepted only by the designated gateway, only with a syntactically valid explicit host:port authority and only when the exact job policy allows the tuple.
- The gateway resolves and pins the destination itself; it does not delegate DNS resolution to the worker or chain to an arbitrary upstream proxy.
- Empty/invalid ports, wildcard ports, arbitrary CONNECT targets, proxy chaining and nested tunnels are denied.
- For hostname-based TLS CONNECT, the gateway SHOULD inspect the ClientHello without decrypting application data and require visible SNI to match the normalized CONNECT authority. Missing SNI, mismatch or ECH is denied in the baseline unless a separately reviewed profile provides equivalent authority binding.
- TLS certificate verification remains the responsibility of the TLS client unless a separately approved TLS-terminating gateway profile is used.
- A pass-through CONNECT tunnel cannot inspect encrypted HTTP Host, path, headers or body. Therefore v0.1.0 HTTPS CONNECT guarantees the authorized CONNECT authority, port and pinned network endpoint; it does not claim path-level or encrypted HTTP virtual-host enforcement. If exact inner HTTP authority/path enforcement is required, use a separately reviewed TLS-terminating gateway or a dedicated non-shared endpoint. This limitation MUST be visible in capability evidence and policy decisions.

## 7. IPv4/IPv6 selection and retries

Both address families are evaluated under the same policy. An implementation may use Happy Eyeballs for availability only after all candidate addresses have passed policy. It MUST NOT race an unvalidated family, fall back to a host resolver, or retry an address removed/expired from the validated set. IPv4-mapped IPv6 is rejected; NAT64 is subject to Section 5.2. Any retry is a new connection authorization event.

## 8. Audit and privacy

For each decision/connection, record a bounded structured event containing job/attempt identity, policy/rule ID, normalized destination authority, transport/port, selected IP, address-family, resolver/configuration fingerprint, decision, reason code, timestamp and connection correlation ID.

Do not record credentials, authorization headers, request/response bodies, full URL paths or query strings by default. DNS query names and destination hostnames may be sensitive; access to these logs is restricted and retention is policy-defined. Logs are append-only/tamper-evident where supported and never treated as proof of enforcement by themselves.

## 9. Required failure behavior

Any missing/unknown policy, resolver uncertainty, malformed authority, unsupported protocol, incomplete address classification, stale evidence, gateway unavailability, policy mismatch or inability to enforce the exact tuple results in deny. No direct-connect fallback is permitted. A provider that cannot prove worker-to-gateway-only routing and gateway-to-approved-destination enforcement is not eligible for real dispatch.

## 10. Conformance and assurance

The design is mapped to NET-001..NET-016 in the provider conformance suite. Proposed deterministic offline fixtures are in schemas/pebc/v0.1.0/network-test-vectors.json; these are expected-result definitions, not executed test evidence. Offline P0 tests can validate normalization, address classification, resolver fixtures, policy decisions and redirect logic. P1/P2 tests require a dedicated non-production provider and synthetic endpoints. P3 bypass/containment tests require separate written authorization and a disposable target.

A passing policy-unit test is not evidence that a provider firewall, proxy, route table, metadata service or isolation boundary enforces the decision. Operational qualification requires independently collected evidence for the exact provider configuration and trust topology.

## 11. Consequences and residual limitations

- All egress is deny-by-default and may require explicit rule authoring for each external service.
- UDP, QUIC/HTTP/3 and generic DNS are unavailable in the baseline.
- HTTPS pass-through cannot enforce encrypted HTTP path or inner Host without TLS termination; this is an explicit capability limitation.
- DNS and IANA registry changes affect the configuration fingerprint and may invalidate evidence.
- A gateway outage blocks egress; availability is subordinate to containment.
- No gateway, firewall, proxy, provider topology or runtime has been implemented or tested by this decision.
- Codespaces Docker remains unqualified; this decision does not authorize exposing its socket or using a same-trust-domain proxy as a security boundary.

## 12. Sources

- OWASP SSRF Prevention Cheat Sheet: DNS rebinding, exact allowlisting, connection pinning, IPv4/IPv6 and metadata protections.
- IANA IPv4 and IPv6 Special-Purpose Address Registries: current special-purpose classification.
- RFC 8305: dual-stack DNS and connection-attempt behavior; only validated candidates may be raced.
- RFC 9110 and RFC 9112: HTTP redirects, CONNECT authority and proxy request-target semantics.
- RFC 6890: special-purpose address registry framework.

## 13. Acceptance state

**P2A-04 design output: accepted architecture decision (ADR-0004).** Review/approval was confirmed on 2026-12-09; attributable approval metadata still needs to be attached. Implementation, provider conformance, P3 bypass testing and topology-specific evidence remain outstanding. P2A-GATE remains BLOCKED; real dispatch remains DENIED; mock-only remains the sole permitted execution mode.

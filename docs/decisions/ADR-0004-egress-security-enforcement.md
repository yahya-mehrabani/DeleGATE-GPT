# ADR-0004: Enforce worker egress at an external gateway and network boundary

- **Status:** Accepted (formal approval reported 2026-12-09; attributable approval metadata pending transcription)
- **Date:** 2026-12-09
- **Related:** PEBC v0.1.0-draft; ADR-0001..0003; T-08; NET-001..NET-016
- **Decision record:** docs/acceptance/pebc-v0.1.0/network-security-decision.md

## Context

PEBC v0.1.0-draft requires deny-by-default egress and exact host/IP allow rules. The existing contract does not sufficiently define DNS rebinding resistance, address classification, redirects, proxy/CONNECT, UDP/QUIC, IPv6 translation, metadata routes or how to prevent worker bypass. Application URL validation alone cannot bind a hostname check to the socket destination, and a proxy inside the worker trust domain is not an independent security boundary.

## Proposed decision

1. All worker egress is denied at an infrastructure network boundary outside the worker trust domain.
2. The only baseline outbound path is a separately administered, application-aware Egress Gateway. Worker proxy environment variables are not enforcement.
3. The gateway authenticates a job-scoped identity and evaluates exact (job, destination, transport, port, application protocol) rules at connection time.
4. The gateway exclusively owns DNS resolution, validates complete A/AAAA/CNAME results against versioned IANA IPv4/IPv6 special-purpose registries and deployment-specific deny routes, and pins each socket to a validated address.
5. Every retry, fallback, Happy-Eyeballs candidate, redirect and new connection is independently checked. No unchecked second DNS lookup or direct-connect fallback is allowed.
6. Private, loopback, link-local, shared, unique-local, multicast, unspecified, reserved, documentation, benchmarking, metadata, host, broker, control-plane and other non-globally-reachable destinations are denied.
7. IPv4-mapped IPv6 and scoped IPv6 are rejected. NAT64/translation is disabled unless post-translation destination enforcement is evidenced.
8. HTTP redirects are followed only by the gateway, with a five-hop bound, full per-hop revalidation, no HTTPS downgrade and no automatic replay of non-safe methods.
9. CONNECT is restricted to explicit host:port tuples. Worker direct DNS, DoT/DoH resolver channels, UDP, QUIC/HTTP/3, ICMP, raw IP and proxy chaining are denied in the baseline.
10. HTTPS CONNECT is a pass-through tunnel: authority/IP/port are enforced, but encrypted inner HTTP Host/path cannot be enforced without TLS termination. The limitation is explicit in the capability profile.
11. Missing policy, incomplete DNS, unknown address classification, stale evidence, gateway failure or unenforceable controls fail closed.
12. Provider conformance tests NET-001..NET-016 make the requirements testable. P3 bypass tests require separate authorization and disposable infrastructure.

## Alternatives considered

- **Application URL validation only:** rejected; vulnerable to DNS rebinding/TOCTOU, redirect and alternate-route bypass.
- **Worker-local proxy/sidecar only:** rejected; worker-controlled code or network namespace may bypass it.
- **Block private IPs but permit direct egress:** rejected; does not constrain arbitrary public destinations or control-plane routes and is brittle as registries change.
- **Transparent network firewall only:** insufficient for hostname policy, redirects, DNS and HTTP authority semantics; retained as an independent second layer.
- **TLS interception for every HTTPS flow:** not selected as the baseline because it changes trust/privacy and certificate semantics; may be a separately reviewed profile where inner HTTP authority/path enforcement is mandatory.

## Consequences

- Network access becomes explicit and least-privilege; unsupported protocols are unavailable by default.
- Gateway and network enforcement become part of the trusted computing base and require separate administration, evidence and conformance.
- DNS and IANA registry snapshots must be versioned and included in configuration fingerprints.
- End-to-end HTTPS CONNECT cannot enforce encrypted HTTP virtual-host/path semantics; capability claims must not overstate this.
- No runtime or provider is qualified by this ADR. Codespaces Docker remains unqualified.
- Real dispatch remains denied until a concrete topology, provider evidence, conformance and formal acceptance exist.

## Acceptance criteria

- Security review approves the destination tuple, DNS/CNAME, IP registry, NAT64, redirect, CONNECT, UDP/QUIC and failure semantics.
- PEBC contract, schema descriptions, threat model and conformance suite are reconciled.
- NET-001..NET-016 have deterministic P0 vectors and clearly scoped P1/P2/P3 evidence requirements.
- A concrete broker/gateway/provider topology is selected and its worker-bypass boundary independently reviewed.
- Any provider qualification evidence is bound to the exact configuration fingerprint.
- Formal PEBC package approval is recorded separately; this proposed ADR does not itself approve implementation or real dispatch.


## Approval record

The repository owner confirmed on 2026-12-09 that an Independent Security Review was completed and ADR-0004 was formally approved. Reviewer identity, approval artifact/URL, exact reviewed digest and attributable signature were not supplied in that update and remain to be attached to the controlled Acceptance Package. This does not reopen the design decision, but it does prevent claiming a fully digest-pinned PEBC package acceptance or provider qualification.

**Scope:** ADR-0004 is an accepted architecture decision. No gateway/provider/runtime is thereby implemented or qualified. P2A-GATE and real dispatch remain blocked.

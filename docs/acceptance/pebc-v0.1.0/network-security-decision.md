# Network Security Decision — PEBC v0.1.0

- **Status:** OPEN — no final network decision accepted
- **Decision owner:** Security Lead (individual TBD)
- **Runtime owner:** Runtime Platform Lead (individual TBD)
- **Date:** TBD

## 1. Security objective

A worker must not reach an unapproved destination by manipulating DNS, redirects, IP address forms, proxy behavior, alternate protocols or metadata services. Egress defaults to deny. Enforcement must be outside worker control.

## 2. Proposed baseline (not yet accepted)

- Permit only explicit destination tuples bound to a job policy.
- Treat hostnames as exact normalized IDNA2008 names; no wildcard or implicit suffix matching.
- Bind DNS resolution results to the actual connection. Re-evaluate policy for every connection and every redirect hop.
- Deny loopback, private, link-local, unspecified, multicast, reserved and metadata/service ranges by default, for both IPv4 and IPv6.
- Deny direct-IP access unless the exact IP literal is explicitly authorized.
- Deny worker-selected proxy/resolver paths and alternate transports unless separately and explicitly specified.
- Enforce egress using a broker-controlled proxy/firewall or provider network policy that the worker cannot alter.
- Log the normalized requested destination, resolved address decision, port, transport, protocol and policy result without logging credentials or sensitive payloads.

These bullets are a review baseline, not a normative decision until edge cases below are resolved and reviewers sign.

## 3. Decision matrix — unresolved items

| Topic | Required decision | Current state |
|---|---|---|
| IDNA2008 | Library/profile, A-label handling, Unicode input, case folding, trailing dot | OPEN |
| DNS | A/AAAA, CNAME depth/loops, multiple answers, TTL, rebinding, connection pinning | OPEN |
| IPv4 | Canonical textual forms, integer/octal/hex/short forms, mapped forms | OPEN |
| IPv6 | Canonical form, zone IDs, mapped IPv4, unique-local, link-local, multicast, transition mechanisms | OPEN |
| Redirects | Max hops, scheme/port changes, cross-origin, credential stripping, re-resolution/revalidation each hop | OPEN |
| Metadata | Explicit provider metadata ranges/endpoints, DNS aliases, IPv6 metadata paths | OPEN |
| Proxying | CONNECT, proxy environment variables, transparent proxy, DoH, custom resolver | OPEN |
| Protocols | TCP/UDP and HTTP/HTTPS application semantics; QUIC/HTTP3 and other protocols | OPEN |
| Ports | Exact port allowlist and default-port treatment | OPEN |
| Enforcement | Broker, external egress gateway/firewall, provider policy responsibilities | OPEN |
| Observability | Decision log schema, privacy, correlation and retention | OPEN |

## 4. Required adversarial vectors

At minimum test:
- DNS answers that mix public and prohibited addresses.
- DNS answer changes between policy check and connection.
- CNAME chains that terminate in prohibited ranges.
- Redirect to a prohibited host, IP literal, alternate port or scheme.
- Redirect loops and excessive redirect count.
- IPv4-mapped IPv6 and alternate IPv4 textual representations.
- IPv6 link-local with zone identifier, unique-local and metadata destinations.
- Direct IP that does not match an authorized hostname/address tuple.
- Proxy/DoH environment override and attempted egress bypass.
- UDP/QUIC or other unapproved transport.
- DNS rebinding between repeated connections.

Expected result must be explicit for each vector. No provider enforcement result may be claimed from a unit test or design review.

## 5. Enforcement ownership

| Control | Required enforcement point | Owner role | Evidence |
|---|---|---|---|
| Policy normalization and authorization | Trusted control plane | Control Plane Lead | Unit/semantic tests |
| DNS resolution and destination binding | External egress gateway or equivalent trusted network layer | Runtime Platform Lead | Integration evidence |
| Redirect validation | Trusted egress component; every hop | Runtime Platform Lead | Redirect test vectors |
| Private/link-local/metadata deny | Network firewall/provider policy plus egress component | Security + Runtime Platform | Provider-specific evidence |
| Worker cannot alter egress policy | Provider/network admin boundary | Runtime Platform Lead | Reachability/config evidence |
| Audit and redaction | Trusted broker/evidence service | Security Operations | Log review |

## 6. Approval record

- Security Lead: NOT SIGNED
- Runtime Platform Lead: NOT SIGNED
- Project Owner: NOT SIGNED
- Decision date: TBD
- Decision version/digest: TBD

Until accepted, the existing PEBC default-deny principle remains; no permissive interpretation may be inferred. Real dispatch remains denied.

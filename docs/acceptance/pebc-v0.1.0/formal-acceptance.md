# Formal Acceptance Record — PEBC v0.1.0

- **Status:** NOT ACCEPTED
- **Acceptance package:** PEBC v0.1.0
- **Gate:** P2A-GATE
- **Decision date:** TBD

## 1. Scope of acceptance

Acceptance, if granted, applies only to the exact digests and versions listed below:
- PEBC contract;
- canonical JSON Schema and test vectors;
- provider conformance suite;
- execution threat model;
- network security decision;
- selected broker/provider topology;
- risk register and residual-risk dispositions;
- test and JCS interoperability reports.

Acceptance of these design artifacts does not certify a provider, runtime, isolation boundary or production deployment.

## 2. Immutable artifact manifest

| Artifact | Version | SHA-256 / immutable reference | Reviewed |
|---|---|---|---|
| PEBC contract | 0.1.0-draft / proposed accepted revision TBD | TBD | NO |
| JSON Schema | 0.1.0 | TBD | NO |
| Schema vectors | 0.1.0 | TBD | NO |
| Conformance suite | revision TBD | TBD | NO |
| Threat model | revision TBD | TBD | NO |
| Network decision | revision TBD | TBD | NO |
| Topology decision | revision TBD | TBD | NO |
| Risk register | revision TBD | TBD | NO |
| Test results | revision TBD | TBD | NO |
| JCS report | revision TBD | TBD | NO |

Do not sign against a mutable branch name without recording exact content digests.

## 3. Mandatory gate checklist

| Criterion | Required evidence | Status |
|---|---|---|
| Strict parser tests pass | PARSE-001..011, exact limits and CI evidence | NOT COMPLETE |
| Two independent JCS implementations interoperate | Canonical byte and SHA-256 equality report | NOT COMPLETE |
| Network semantics decided and tested | Accepted ADR-0004 plus provider enforcement evidence | NOT COMPLETE — decision accepted; provider evidence absent |
| Lifecycle/idempotency/lease/attempt/termination semantics reconciled | Independent human re-review, reference-model evidence and P1/P2 provider conformance | IN PROGRESS — RVR-001..RVR-007 remediated at model/schema/contract scope; 54/54 offline reference vectors and 117 unit tests per Python version pass in CI 48475265656; independent human review and provider tests remain pending |
| Every Critical/High risk has named owner and due date | Completed risk register | NOT COMPLETE |
| Concrete topology selected | Approved topology decision and diagrams | NOT COMPLETE |
| Threat model reviewed against topology | Updated threat model and review record | NOT COMPLETE |
| Cross-artifact contradictions closed | Final review report | NOT COMPLETE |
| Required approvals recorded | Attributable dated approvals over exact digests | NOT COMPLETE |

## 4. Required approvals

| Role | Required decision | Name | Decision | Date | Signature / attributable approval reference |
|---|---|---|---|---|---|
| Project Owner | Accept package and residual risk within authority | TBD | NOT SIGNED | TBD | TBD |
| Security Lead | Accept threat model, network decision and security evidence | TBD | NOT SIGNED | TBD | TBD |
| Runtime Platform Lead | Accept topology and enforcement feasibility | TBD | NOT SIGNED | TBD | TBD |
| Contract/API Owner | Accept PEBC semantics, schema and compatibility | TBD | NOT SIGNED | TBD | TBD |
| Independent Reviewer | Confirm evidence and cross-artifact consistency | TBD | NOT SIGNED | TBD | TBD |

Approvals may be recorded in an attributable review/commit process only if the exact digests and decision text are preserved. A Git commit authored by a contributor is not by itself a security approval.

## 5. Conditions, dissent and waivers

- Conditions on acceptance: NONE RECORDED
- Dissenting opinions: NONE RECORDED
- Approved waivers: NONE
- Residual risks explicitly accepted: NONE
- Review/expiry date: TBD

No waiver may convert unknown mandatory isolation evidence or worker-to-control-plane reachability into an accepted state.

## 6. Decision

**Current decision: NOT ACCEPTED — P2A-GATE BLOCKED.** ADR-0004 is separately reported formally approved and is not equivalent to acceptance of the full PEBC package.

Python Interface remains NOT STARTED. Real worker dispatch remains DENIED. Mock-only remains the sole permitted execution mode. Even after this design package is accepted, provider qualification and real execution require separate implementation, testing, risk review and authorization gates.


## 7. Digest-pinned lifecycle review handoff

The focused lifecycle review packet is prepared under [lifecycle-human-review-handoff.md](lifecycle-human-review-handoff.md). Its exact artifact digests and CI job-log digests are recorded in [lifecycle-review-manifest.json](lifecycle-review-manifest.json).

The human review status remains **PENDING / NOT SIGNED**. The handoff package does not satisfy the Independent Reviewer approval row until a separate reviewer records an attributable decision against the exact manifest and package commit. The focused lifecycle review manifest does not replace the full PEBC package manifest, risk ownership, topology approval, or provider qualification evidence.

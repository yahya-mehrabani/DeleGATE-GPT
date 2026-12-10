# PEBC v0.1.0 — Critical/High Risk Register

- **Status:** INCOMPLETE — role-level assignments exist; named individuals and due dates are missing
- **Risk acceptance authority:** Project Owner, with Security Lead review
- **Last reviewed:** 2026-12-09

## Ownership rules

A role is not a named owner. Each row must be updated with one accountable human, a due date, linked evidence and an explicit disposition. Do not invent names or deadlines. Shared contributor teams may support but do not replace the accountable individual. Adapter authors cannot self-approve their own isolation evidence.

## Register

| Risk ID / threat | Rating | Accountable role | Named individual | Due date | Required treatment / closure evidence | Status |
|---|---|---|---|---|---|---|
| R-01 / T-02,T-03 Worker escape or control-plane reachability | Critical | Security Lead + Runtime Platform Lead | TBD | TBD | Separate broker trust domain; no worker socket/host credentials; independently evidenced boundary and P3 review | OPEN — blocks dispatch |
| R-02 / T-14,T-20 False/stale isolation evidence or provider false assurance | Critical | Security Lead | TBD | TBD | Independent source attribution, signatures, expiry/fingerprint invalidation, residual-risk decision | OPEN — blocks qualification |
| R-03 / T-03 Docker socket authority in current Codespaces context | Critical | Runtime Platform Lead | TBD | TBD | Never expose socket to workers; selected topology must remove shared worker trust; document endpoint/daemon assumptions | OPEN — Docker unqualified |
| R-04 / T-04,T-05 Broker confused deputy, parser differential or policy/spec substitution | High | Control Plane Lead + Security Lead | TBD | TBD | Strict parser, digest-to-approval binding, authenticated principal, no provider passthrough; test evidence | OPEN |
| R-05 / T-09 Credential exfiltration | High | Identity/Credentials Lead | TBD | TBD | Job-bound short-lived grants, audience/scope/expiry, revocation, no ambient credentials | OPEN |
| R-06 / T-12 Malicious artifact/downstream compromise | High | Workspace/Verification Lead | TBD | TBD | Bounded collection, hostile-file handling, isolated scanning, no automatic execution/apply | OPEN |
| R-07 / T-15,T-16 Orphaned worker or failed cleanup | High | Runtime Platform Lead | TBD | TBD | Termination confirmation, reconciliation, quarantine, revocation, alert/admission control | OPEN |
| R-08 / T-07,T-17 Resource exhaustion/cost abuse | High | Runtime Platform + FinOps/Operations Lead | TBD | TBD | Hard enforceable limits, admission budgets, monitoring and provider ceiling tests | OPEN |
| R-09 / T-19 Adapter supply-chain compromise | High | Software Supply Chain Lead | TBD | TBD | Pinned/reviewed dependencies, reproducible signed builds, provenance, vulnerability response/revocation | OPEN |
| R-10 / T-08 Egress policy bypass, DNS rebinding, redirect or alternate transport reaches an unapproved destination | High | Security Lead + Runtime Platform Lead | TBD | TBD | External worker-deny network boundary; separately administered gateway; DNS pinning; registry-based IP policy; NET-001..NET-016 evidence on selected topology | OPEN — design proposed; implementation/evidence absent |

## Disposition rules

- Critical risk cannot be accepted while worker-to-control-plane reachability or mandatory isolation evidence is unknown.
- A risk is not closed because a control is merely proposed or documented.
- Acceptance requires residual risk, business rationale, scope, expiry/review date, compensating controls and named approving authority.
- Any waiver is explicit, bounded and attributable; it cannot bypass mandatory security invariants.
- Risk state changes must reference test results, topology evidence or approved decisions.

## Review log

| Date | Reviewer | Change | Evidence |
|---|---|---|---|
| 2026-12-09 | Initial scaffold | Existing role-based assignments transcribed; names/dates intentionally TBD | Threat model §11 |

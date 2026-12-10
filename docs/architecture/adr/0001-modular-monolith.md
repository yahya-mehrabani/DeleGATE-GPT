# ADR 0001: Modular monolith

- Status: Proposed
- Date: 2026-12-09

Baseline repository has no implementation stack. A distributed design adds operational complexity before requirements are measured. Proposal: start with modular monolith and explicit interfaces for orchestration, policy, adapters, runtime supervision, workspace, isolation, evidence, evaluation and audit.

Consequences: lower operational burden and deterministic testing; requires strict dependency direction and no shared mutable worker state. Does not provide execution isolation. Revisit if measured throughput, availability or multi-host requirements demand independent scaling.

# ADR-001: Use an offline bounded exact solver with explicit compatibility

## Status

Accepted

## Date

2026-08-27

## Context

FixYield recommends destructive use of donor devices. The recommendation must be reproducible, inspectable, and honest about what the software knows. Automatic compatibility lookup would introduce volatile external data and could turn similar-looking part names into unsafe assumptions. A heuristic-only optimizer could quietly produce a worse plan while appearing authoritative.

## Decision

Use a standard-library Python branch-and-bound solver over an explicit JSON contract. Each repair need declares accepted opaque SKUs; each physical part instance has one SKU and can be consumed once. Donor activation costs and teardown limits are modeled directly.

Search is exact only when it exhausts the search space. A configurable hard node budget protects local use from runaway inputs; exhausting that budget produces `incomplete`, never `optimal`.

Runtime is offline and dependency-free. Reports contain allocation provenance and unresolved evidence. No compatibility, condition, safety, or repair procedure is inferred.

## Alternatives considered

### Mixed-integer programming dependency

Rejected for v0.1. It would simplify model expression but add a large runtime and packaging surface. The bounded MVP can prove its contract with a focused solver.

### Greedy allocation

Rejected. Shared donors and scarce parts make local choices globally wrong, and a plausible-but-suboptimal destructive recommendation is unacceptable without an explicit approximation label.

### Hosted repair-management application

Rejected. Existing products already manage tickets and inventory. Hosting, accounts, and integrations would obscure the novel decision core.

### Automatic part compatibility search

Rejected. Compatibility data is external, incomplete, and safety-relevant. FixYield consumes reviewed acceptance sets instead.

## Consequences

- Results are deterministic and auditable within documented limits.
- Large scenarios may hit the node limit and require decomposition or a higher explicit budget.
- Initial adoption requires authoring or converting JSON.
- Future adapters can target the stable scenario contract without changing solver semantics.

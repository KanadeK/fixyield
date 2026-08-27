# FixYield: get more repairs from the parts already on the bench

## Problem statement

How might we help repair cafes and small refurbishers decide which donor devices to dismantle and where to allocate their parts, without guessing compatibility or replacing technician judgment?

## Directions explored

1. **FixYield donor allocation** — exact batch planning across repair needs, loose stock, donor parts, and teardown limits.
2. **SeedCircle seed-swap matching** — fair wishlist matching with packet and postage constraints.
3. **CoverGrid understudy resilience** — expose scene-level cast coverage gaps and single points of failure.
4. **NegLink archive reconciliation** — match physical negative sleeves, contact sheets, and digital scans.
5. **ShardFit stained-glass scraps** — assign color- and grain-constrained pattern pieces to offcuts.
6. **BOM alternative allocator** — allocate approved substitute electronics parts across build quantities.

The stained-glass and BOM directions were rejected because mature generic nesting and electronics BOM ecosystems already solve much of their core. The seed, theatre, and negative-archive directions have narrower or less directly evidenced demand. FixYield addresses a documented spare-part bottleneck while staying small enough to prove with an exact offline core.

## Recommended direction

Build a CLI that treats compatibility as reviewed input and produces a reproducible allocation receipt. It makes a destructive donor decision visible before anyone reaches for a screwdriver: what will be dismantled, which exact part serves which need, what repair value is gained, and why other jobs remain unresolved.

This is not another ticket dashboard. Existing repair platforms record inventory, repairs, and teardowns; FixYield is the missing batch decision layer between them.

## Key assumptions to validate

- [x] Direct GitHub searches for six cannibalization/donor-allocation query families returned no matching repository on 2026-08-27.
- [x] Repair-sector sources describe spare-part availability and donor teardown as real workflow concerns.
- [ ] Real workshops can export or author exact SKU acceptance sets without excessive effort; v0.1 tests the data model with reviewable JSON.
- [ ] Users value an offline standalone report enough to integrate it manually before adapters exist.

## MVP scope

- Exact, bounded allocation of unique stock and donor part instances.
- Reviewed SKU compatibility only.
- Repair scores, donor preserve scores, teardown count, and teardown-minute limits.
- Stable JSON, CSV, and standalone HTML reports.
- Explicit optimal, no-repair, invalid-input, and incomplete-search outcomes.
- Realistic fixtures, package, CI, release assets, and acceptance commands.

## Not doing

- **Repair ticket management** — mature tools already cover it.
- **Automatic compatibility lookup** — unsafe inference and external-data maintenance would dominate the MVP.
- **Electrical or repair instructions** — FixYield plans allocations, not procedures.
- **Marketplace purchasing or pricing** — requires accounts, volatile APIs, and commercial integrations.
- **GUI or hosted service** — the first release proves the solver and report contract.
- **Heuristic result labeled as optimal** — node-limited runs fail explicitly.

## Open questions

- Which repair platforms should receive import adapters after real users validate the JSON model?
- Should a future objective optimize environmental impact, cash value, turnaround time, or named objective profiles?


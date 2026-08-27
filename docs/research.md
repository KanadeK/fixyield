# Differentiation research

Research date: 2026-08-27.

## Local and prior-project boundary

The top-level `D:\我的\GitHub` inventory was searched by package description and README terms, not only directory names. No existing project described repair-part cannibalization, donor-device allocation, or parts harvesting. Existing planners cover unrelated domains such as screen-printing meshes, SMT feeder changes, dishwasher racks, clothing hand-me-downs, and furniture paths; FixYield does not reuse their problem contract or implementation.

Prior released projects and discussed-but-unbuilt Syncuisine were also excluded before selection.

## Public alternatives examined

- [Circularity Repair Cafe Hub](https://github.com/Zesty0wl/circularity-repair-cafe-hub) manages intake, queues, repair notes, parts, and impact reporting. It does not describe donor-selection or multi-repair part allocation.
- [The Lend Engine repair workflow](https://www.lend-engine.com/software-for-repair-cafes) tracks jobs waiting for spare parts, but does not expose a cannibalization optimizer.
- [Oprela Teardown](https://www.oprela.com/help/teardown) records parts removed from a donor into inventory. Its documented flow is record keeping after a donor is selected, not deciding which donor should be sacrificed across competing repairs.
- Research on [repair-shop cannibalization and spares allocation](https://www.sciencedirect.com/science/article/abs/pii/S0305054818301412) describes the decision as cumbersome and algorithmic, supporting the need for a decision tool without providing a reusable community CLI.
- A sector study reports that unavailable or unaffordable spare parts cause some repair-cafe visitors to abandon repairs and send items to e-waste: [South Australia repair and maintenance services study](https://www.greenindustries.sa.gov.au/documents/SA-repair-maintenance-services-sector-study.pdf?downloadable=1).

GitHub searches for `cannibalization optimizer repair`, `donor device parts`, `salvage allocation parts`, `repair parts optimizer`, `parts harvesting repair`, and `spares allocation cannibalization` returned no direct repository matches on the research date. This is evidence of differentiation, not proof that no private, unindexed, academic, or differently named implementation exists.

## Rejected directions

- **Stained-glass offcut assignment:** attractive and visually demonstrable, but [SVGnest](https://github.com/Jack000/SVGnest) and [Deepnest](https://github.com/Jack000/Deepnest) already provide mature, highly starred vector nesting cores. A material-specific wrapper would risk being a narrow skin over existing work.
- **Electronics BOM alternatives:** KiCad BOM generators, inventory systems, sourcing tools, and commercial platforms form a crowded ecosystem.
- **Film-negative reconciliation:** adjacent open-source scanning, contact-sheet, and archive tools are active; automatic matching would require a much larger image-processing stack.
- **Seed-swap matching and theatre coverage:** direct repositories were sparse, but demand evidence was weaker than the documented repair-parts bottleneck.

## Adoption thesis and honest limit

FixYield has shareable-demo potential because it combines right-to-repair, exact optimization, offline privacy, and a visually inspectable teardown receipt. Good positioning, examples, and documentation can earn attention, but star count and traffic are external outcomes and are not guaranteed by implementation quality.

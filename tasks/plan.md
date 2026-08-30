# Implementation plan: FixYield v0.1.0

## Overview

Deliver one complete offline workflow: validate a reviewed repair scenario, find the exact best allocation within a node budget, write an auditable report bundle, install the package in a clean environment, and publish verified GitHub Release assets.

## Architecture decisions

- Immutable typed models separate untrusted JSON from trusted solver code.
- Branch-and-bound activates donor costs only when one of its parts is allocated.
- Report generation is pure; CLI output-directory creation is atomic.
- A standard-library runtime keeps installation and offline use small.

## Phase 1: Contract and solver

- Task 1: Define model parsing and validation from behavior-first tests.
- Task 2: Implement exact allocation objective, resource constraints, deterministic ties, and node-limit outcome.

### Checkpoint

- Focused model and solver suites pass; a hand-checkable scenario returns the expected plan.

## Phase 2: User workflow

- Task 3: Implement version, validate, and plan CLI behavior with atomic output semantics.
- Task 4: Render stable JSON, CSV, and escaped standalone HTML reports.
- Task 5: Commit realistic, impossible, and competing-resource examples.

### Checkpoint

- End-to-end CLI tests cover exits 0, 1, and 2 and verify exact artifact sets.

## Phase 3: Release engineering

- Task 6: Add package metadata, lockfile, full check script, and clean-wheel acceptance.
- Task 7: Add README, input/report/architecture/troubleshooting/security/contribution/release docs.
- Task 8: Add cross-platform CI, tag release workflow, and repository metadata.

### Checkpoint

- The complete local gate passes with at least 90% branch coverage and a clean worktree.

## Phase 4: Publication

- Task 9: Review correctness, simplicity, security, provenance, and contributor hygiene.
- Task 10: Create the public repository, push main, verify CI, tag `v0.1.0`, verify Release assets, and install the released wheel.
- Task 11: Send Gmail self-delivery with verified links, acceptance commands, results, and limitations.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Search explosion | Slow or misleading result | Hard node budget; incomplete status; bounded schema; exactness tests |
| False compatibility | Unsafe recommendation | Opaque explicit SKUs only; no inference; human-review warnings |
| Output injection | Misleading HTML or spreadsheet execution | HTML escaping, CSV neutralization, and adversarial-string tests |
| GitHub authentication drift | Remote release blocked | Verify early; official `gh auth login` only if needed; never extract credentials |
| Similar-project overlap | Violates selection goal | Local metadata inventory plus multi-query GitHub and web research retained in docs |

## Open questions

None for v0.1.0.

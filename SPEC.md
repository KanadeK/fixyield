# Spec: FixYield v0.1.0

## Assumptions

1. Target users are repair cafes, refurbishers, and small electronics workshops that already know which concrete SKUs are approved for each repair need.
2. FixYield never infers compatibility; input is the reviewed compatibility contract.
3. A recommendation is planning evidence, not permission or instructions to open, energize, or repair a device.
4. The user delegated project choice and full delivery, so the first release is a public MIT-licensed `KanadeK/fixyield` repository at version `0.1.0`.
5. Exact search is bounded. If the configured node budget is exhausted, the result is explicitly incomplete and cannot be reported as optimal.
6. GitHub Release assets are required; publishing to PyPI is outside v0.1.0.

## Objective

Build an offline CLI that answers one decision: given repair jobs, loose stock, donor devices, reviewed part compatibility, and teardown limits, which jobs can be completed and which donors should be dismantled to maximize declared repair value?

The solver uses this lexicographic objective:

1. maximize the sum of completed repair scores;
2. maximize the number of completed repairs;
3. minimize the total declared preserve score of dismantled donors;
4. minimize teardown minutes;
5. minimize donor count;
6. use stable lexical tie-breaking for reproducibility.

Each need consumes one unique part instance. A donor's teardown minutes and preserve score are charged once if any of its parts are used. The solver respects maximum teardown count and minutes, retains every allocation edge, and explains unresolved jobs.

## Public commands and exit codes

```text
fixyield validate SCENARIO.json
fixyield plan SCENARIO.json --output OUTPUT_DIR [--max-nodes N]
fixyield version
```

- Exit `0`: input valid, or an optimal plan completes at least one repair.
- Exit `1`: valid scenario but no repair can be completed, or search stopped at the node limit. Diagnostic reports are still written.
- Exit `2`: invalid input, I/O failure, output conflict, or CLI misuse. No partial output directory is left behind.

`plan` writes exactly:

- `report.json`: versioned machine-readable result and evidence;
- `allocations.csv`: one row per need-to-part allocation;
- `report.html`: standalone, script-free human report.

## Input contract

- `schema_version`: integer `1`.
- `name`: non-empty scenario label.
- `limits`: `max_teardowns` and `max_teardown_minutes`, both non-negative integers.
- `repairs`: jobs with unique `id`, positive integer `score`, and one or more needs.
- `stock`: unique loose part instances with `id` and `sku`.
- `donors`: devices with unique `id`, non-negative `preserve_score`, non-negative `teardown_minutes`, and zero or more unique part instances.

Each need has a unique per-repair `id` and a non-empty `accepts` list of exact SKUs. SKUs are opaque strings. IDs are unique across all physical part instances. Unknown fields fail validation so typos cannot silently change a plan.

Boundary limits prevent accidental denial of service: maximum 2 MiB JSON, 24 repairs, 24 donors, 256 total parts, 8 needs per repair, and 32 accepted SKUs per need.

## Tech stack

- Python 3.11+ with a standard-library-only runtime.
- `uv` for locked development and release environments.
- pytest + branch coverage, Ruff, strict mypy, build, and pip-audit for release checks.
- Hatchling for wheel and source-distribution builds.

## Commands

```text
Sync:        uv sync --locked --all-extras --dev
Focused:     uv run pytest -p no:cacheprovider --basetemp build/pytest tests/test_solver.py -q
Test:        uv run pytest -p no:cacheprovider --basetemp build/pytest -q --cov=fixyield --cov-branch --cov-report=term-missing
Lint:        uv run ruff format --check src tests scripts && uv run ruff check src tests scripts
Type check:  uv run mypy src scripts
Build:       uv build
Full gate:   uv run python scripts/check.py
Demo:        uv run fixyield plan examples/repair-cafe.json --output build/demo
```

## Project structure

```text
src/fixyield/model.py    boundary parsing and immutable typed models
src/fixyield/solver.py   exact bounded allocation search
src/fixyield/report.py   stable JSON, CSV, and escaped HTML artifacts
src/fixyield/cli.py      command parsing, exit semantics, atomic output
tests/                   behavior, failure, CLI, examples, and package tests
examples/                runnable realistic and blocking scenarios
docs/                    research, contracts, architecture, troubleshooting
scripts/check.py         complete local/release acceptance gate
.github/workflows/       cross-platform CI and tag-driven release assets
```

## Code style

Use immutable domain values and explicit boundary errors. Internal functions receive validated types.

```python
@dataclass(frozen=True, slots=True)
class Need:
    id: str
    accepts: tuple[str, ...]


class ScenarioError(ValueError):
    """The external scenario violates the versioned input contract."""
```

Do not add defensive checks between trusted internal functions, broad exception handlers, silent defaults, or one-use abstraction layers.

## Testing strategy

- Unit tests: parsing, objective ordering, unique consumption, shared donor activation, teardown budgets, deterministic ties, and diagnostics.
- Integration tests: CLI exit codes and atomic output behavior.
- Contract tests: committed examples produce stable artifact sets and key evidence.
- Packaging test: build wheel/sdist, install the wheel into an isolated environment, invoke its console entry point, and solve the realistic example.
- Quality gate: at least 90% branch coverage; Ruff, strict mypy, lock check, pip-audit, archive contents, and clean-wheel execution.

## Boundaries

### Always

- Require explicit accepted SKUs and unique physical part IDs.
- Escape all user strings in HTML and neutralize spreadsheet-formula prefixes in CSV.
- Mark node-limited searches incomplete.
- Preserve deterministic output and allocation provenance.
- Run the full gate before release commits and tags.

### Ask first

- Runtime dependencies, network access, new input schema versions, or changes to objective order.
- Publishing to a package index or integrating a repair-management platform.

### Never

- Infer compatibility, condition, safety, or repairability from free text.
- Execute commands from input or fetch URLs from scenarios.
- Overwrite an existing output directory.
- Commit credentials, generated build output, caches, or environment files.

## Success criteria

- A realistic example proves stock and donor parts are allocated uniquely, shared donor costs are charged once, and the expected optimal repair set is selected.
- Blocking examples prove missing compatibility, resource competition, no-repair, invalid-input, existing-output, and node-limit paths.
- `uv run python scripts/check.py` passes locally on the final commit.
- CI passes on Ubuntu/Python 3.11 and Windows/Python 3.14.
- A public repository, annotated `v0.1.0` tag, non-draft GitHub Release, wheel, source distribution, and example-report ZIP are verified remotely.
- Only `KanadeK` appears as commit author, committer, and GitHub contributor.
- The installed wheel passes the documented acceptance command.
- Gmail self-delivery is sent only after every remote check succeeds.

## Open questions

None block v0.1.0. Future adapters may import Open Repair Data or repair-platform exports, but the first release deliberately accepts a small explicit JSON contract.

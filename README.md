# FixYield

[![CI](https://github.com/KanadeK/fixyield/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/fixyield/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-2f6f4e)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

**Turn a shelf of spare parts and donor devices into an auditable repair plan.**

FixYield is an offline command-line planner for repair cafes, refurbishers, and
small workshops. You describe repair needs, interchangeable SKUs, loose stock,
donor devices, and teardown limits. FixYield finds the best whole-session
allocation instead of greedily giving the first compatible part to the first
job.

It is real optimization software, not an inventory UI. The v0.1.0 runtime uses
only the Python standard library, works without an account or network, and
writes machine-readable plus human-readable evidence for every run.

## Why this exists

A donor device is not just a bag of independent parts. Opening it costs time,
may destroy its remaining reuse value, and can unlock several parts at once.
Meanwhile, one scarce motor or display may fit multiple competing repairs.
Ordinary inventory trackers record those facts but do not decide the best global
allocation.

FixYield fills that narrow gap:

- every physical part is unique and can be allocated once;
- all needs of a repair must be satisfied before its score counts;
- one opened donor is charged once even when several of its parts are used;
- teardown count and teardown minutes are hard limits;
- a bounded exact search reports `incomplete` if it cannot prove optimality;
- unresolved repairs receive actionable blocker codes.

The [research record](docs/research.md) documents the alternatives searched,
the adjacent tools found, and the limits of the novelty claim. It does not claim
that no similar project can ever exist.

## Quick start

From a cloned checkout:

```console
uv sync --locked --all-extras --dev
uv run fixyield validate examples/repair-cafe.json
uv run fixyield plan examples/repair-cafe.json --output demo-report
```

Expected summary:

```text
valid: Saturday Repair Cafe (4 repairs, 6 parts)
optimal: 3/4 repairs, score 22; reports: demo-report
```

Open `demo-report/report.html` locally, import
`demo-report/allocations.csv` into a spreadsheet, or integrate
`demo-report/report.json` into another tool.

To install the released wheel directly from GitHub:

```console
uv tool install https://github.com/KanadeK/fixyield/releases/download/v0.1.0/fixyield-0.1.0-py3-none-any.whl
fixyield version
```

## Input in one minute

Compatibility is always explicit. FixYield never guesses that two model names,
voltages, connectors, or dimensions are interchangeable.

```json
{
  "schema_version": 1,
  "name": "Small bench",
  "limits": {"max_teardowns": 1, "max_teardown_minutes": 20},
  "repairs": [
    {
      "id": "radio-1",
      "score": 8,
      "needs": [
        {"id": "speaker", "accepts": ["speaker/40mm", "speaker/45mm"]}
      ]
    }
  ],
  "stock": [],
  "donors": [
    {
      "id": "donor-a",
      "preserve_score": 2,
      "teardown_minutes": 12,
      "parts": [{"id": "speaker-a", "sku": "speaker/45mm"}]
    }
  ]
}
```

IDs identify physical jobs, needs, donors, and parts. A need's `accepts` list
contains the SKUs that a qualified person has already judged compatible.
`score` expresses repair priority; `preserve_score` expresses the value lost by
opening a donor. Both are local planning weights, not money.

See the [operator guide](docs/guide.md) and [versioned specification](SPEC.md)
for all fields, bounds, diagnostics, and compatibility rules.

## What “best” means

FixYield compares complete feasible plans lexicographically:

1. maximize total completed-repair score;
2. maximize the number of completed repairs;
3. minimize donor preserve score lost;
4. minimize teardown minutes;
5. minimize the number of donors opened;
6. use a stable lexical tie-break for reproducible output.

The solver is exact only when the report says `"optimal": true`. The explicit
node budget bounds difficult inputs. Reaching that budget returns status
`incomplete`, exit code 1, and the best plan found so far; it never silently
labels that plan optimal.

## Outputs

`fixyield plan INPUT --output DIRECTORY` requires a new output path and writes
all three artifacts together:

| File | Purpose |
| --- | --- |
| `report.json` | Versioned integration contract, objective totals, search status, diagnostics |
| `allocations.csv` | One row per repair need and assigned physical part |
| `report.html` | Offline, escaped, human-readable handoff for the repair bench |

An existing output path is never replaced. User text is HTML-escaped. No input
or report is uploaded anywhere.

For spreadsheet safety, CSV cells beginning with `=`, `+`, `-`, or `@`
receive a leading apostrophe. `report.json` preserves the exact original values
for machine integrations.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Input is valid, or a non-empty optimal plan was written |
| `1` | Reports were written, but no repair can be completed or search is incomplete |
| `2` | CLI, input, schema, path, or output error; no successful report is claimed |

## Acceptance

The one-command local gate runs formatting, lint, strict typing, branch
coverage, locked dependency audit, package build, clean-wheel install, and a
real example through the installed console command:

```console
uv sync --locked --all-extras --dev
uv run --no-sync python scripts/check.py
```

Expected final line:

```text
FIXYIELD_CHECK=PASS
```

For a quick behavioral check only:

```console
uv run --no-sync pytest -p no:cacheprovider --basetemp build/pytest -q
```

## Failure and repair flow

| Symptom | Meaning | Next action |
| --- | --- | --- |
| `invalid JSON` or a schema path error | The boundary contract rejected the file | Run `fixyield validate FILE`; correct the exact path named in the error |
| `output already exists` | FixYield protected an existing directory | Choose a new `--output` path or deliberately move the old report yourself |
| `no_repairs` and exit 1 | No complete repair is feasible | Read `unresolved` in `report.json`; add verified inventory or accepted SKUs |
| `incomplete` and exit 1 | The search hit `--max-nodes` | Increase the budget and rerun; do not treat the current plan as proven optimal |
| `uv lock --check` fails | Metadata and `uv.lock` disagree | Run `uv lock`, review the lock diff, then rerun the gate |
| CI fails but local checks pass | Platform or clean-environment difference | Open the failed job, run its named command locally, fix that cause, and rerun the full gate |

FixYield intentionally fails fast on malformed boundary data. It does not
invent compatibility, substitute missing fields, overwrite reports, or swallow
errors.

## Scope and safety

FixYield is decision support. It does not assess electrical safety, battery
condition, legal compliance, part provenance, or the physical compatibility of
a SKU. A qualified person must approve every accepted SKU, teardown, and repair.

The v0.1.0 bounds are deliberately small: at most 24 repairs, 24 donors, 256
physical parts, 8 needs per repair, and 32 accepted SKUs per need. Exact search
is exponential in the worst case; the node budget is the explicit escape hatch.

## Project map

- [`src/fixyield/model.py`](src/fixyield/model.py) — strict schema boundary
- [`src/fixyield/solver.py`](src/fixyield/solver.py) — bounded exact optimizer
- [`src/fixyield/report.py`](src/fixyield/report.py) — stable JSON/CSV/HTML reports
- [`src/fixyield/cli.py`](src/fixyield/cli.py) — commands and exit semantics
- [`examples/`](examples/) — tested runnable scenarios
- [`SPEC.md`](SPEC.md) — v0.1.0 behavior contract
- [`docs/decisions/`](docs/decisions/) — architecture decisions

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and
[SECURITY.md](SECURITY.md) for private vulnerability reporting. Changes to the
input or report contracts require an explicit versioning decision.

FixYield is released under the [MITNC-1.0](LICENSE).

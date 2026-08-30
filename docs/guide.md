# FixYield operator and integration guide

This guide is the practical companion to the normative [`SPEC.md`](../SPEC.md).
If the two disagree, the specification and executable tests win.

## 1. Prepare a scenario

The top-level JSON object has exactly six fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | integer | Must be `1` for FixYield v0.1.0 |
| `name` | non-empty string | Human label for this planning run |
| `limits` | object | Maximum opened donors and total teardown minutes |
| `repairs` | array | Competing jobs, each with a score and one or more needs |
| `stock` | array | Loose physical parts, each usable once |
| `donors` | array | Devices with a preserve cost, teardown time, and physical parts |

Unknown or missing fields fail validation. Numbers must be JSON integers, not
booleans or strings. All IDs are unique within their category, and every
physical part ID is unique across stock and donors.

### Repairs and needs

Each repair contains:

- `id`: stable job ID;
- `score`: integer from 1 through 1,000,000;
- `needs`: one to eight distinct needs.

Each need contains an `id` and one to 32 distinct accepted SKU strings. A repair
earns its score only when every need receives a different compatible physical
part.

### Stock and donors

A stock part has `id` and `sku`. A donor adds:

- `preserve_score`: how strongly the intact donor should be preserved;
- `teardown_minutes`: the one-time effort to open it;
- `parts`: its individually identified usable parts.

When multiple parts come from the same donor, teardown time and preserve score
are charged once. Opening a donor must satisfy both limits.

## 2. Validate before planning

```console
fixyield validate scenario.json
```

Validation reads at most 2 MiB and performs no writes. Exit 0 confirms only that
the JSON matches the contract; it does not confirm physical compatibility or
safety.

## 3. Generate a plan

```console
fixyield plan scenario.json --output report-2026-08-27
```

The output path must not exist. Use a date, event ID, or revision in the name so
prior evidence remains intact.

For a difficult case, set an explicit node budget:

```console
fixyield plan scenario.json --output report-large --max-nodes 5000000
```

Higher budgets can take longer. Only `result.optimal: true` proves the exact
objective was completed.

## 4. Read the reports

### `report.json`

The root contains:

- `report_schema_version`: currently `1`;
- `scenario`: counts and hard limits copied from the input;
- `result`: status, optimality, objective totals, and opened donors;
- `search`: configured and visited node counts;
- `completed`: completed repairs with their allocations;
- `unresolved`: incomplete repairs with blocker evidence;
- `allocations`: a flat integration-friendly list.

Consumers must check `report_schema_version`, `result.status`, and
`result.optimal`; do not infer success only from a non-empty allocation list.

### `allocations.csv`

Columns are stable for report schema 1:

```text
repair_id,need_id,part_id,sku,source,donor_id
```

`source` is `stock` or `donor`. `donor_id` is empty for stock.
Cells beginning with `=`, `+`, `-`, or `@` receive a leading apostrophe
so spreadsheet imports treat them as text. The JSON report retains exact input
values for integrations.

### `report.html`

This is a standalone offline bench handoff. User values are escaped before
rendering. It contains no script and makes no network request.

## 5. Diagnostic codes

| Code | Interpretation |
| --- | --- |
| `no_compatible_part` | At least one need has no inventory candidate |
| `insufficient_distinct_parts` | Candidates exist, but cannot satisfy all needs with unique parts |
| `candidate_parts_allocated` | Compatible parts were used by higher-objective completed repairs |
| `teardown_limit` | Required unopened donors exceed the donor-count limit |
| `teardown_minutes_limit` | Required unopened donors exceed remaining teardown minutes |
| `not_selected_by_objective` | Feasible in isolation, but excluded by the winning global objective |
| `search_incomplete` | The node budget ended before an objective-based exclusion was proved |

`blocking_part_ids`, `blocking_donor_ids`, and `missing_need_ids` narrow the next
inventory or compatibility review. They explain the returned plan; they are not
a proof that buying or harvesting a named part is safe.

## 6. Reproducibility

The solver sorts IDs and uses a lexical final tie-break, so the same valid input,
FixYield version, and node budget produce stable output. Reordering arrays in
the input does not change the selected optimal allocation.

To preserve a decision record, keep the input beside the three reports and
record the output of:

```console
fixyield version
```

## 7. Troubleshooting sequence

1. Run `fixyield validate INPUT` and fix the exact reported path.
2. Ensure every need lists only SKUs a qualified person has approved.
3. If status is `no_repairs`, inspect each unresolved reason and inventory ID.
4. If status is `incomplete`, increase `--max-nodes` and rerun to a fresh path.
5. If the output path exists, choose a new path; FixYield never overwrites it.
6. For source checkout failures, run `uv sync --locked --all-extras --dev`, then
   `uv run --no-sync python scripts/check.py` and repair the first failing named
   command.

Do not delete or rewrite prior reports merely to make a rerun succeed. A new
output path preserves the audit trail.

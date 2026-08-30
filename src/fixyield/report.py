"""Stable report serialization and atomic artifact writing."""

from __future__ import annotations

import csv
import json
import shutil
from html import escape
from pathlib import Path
from tempfile import mkdtemp

from fixyield.model import Scenario
from fixyield.solver import Allocation, Plan

REPORT_FILENAMES = ("report.json", "allocations.csv", "report.html")
CSV_FIELDS = ("repair_id", "need_id", "part_id", "sku", "source", "donor_id")


def plan_document(scenario: Scenario, plan: Plan, *, max_nodes: int) -> dict[str, object]:
    """Build the versioned, machine-readable report document."""

    allocations = [
        {
            "repair_id": item.repair_id,
            "need_id": item.need_id,
            "part_id": item.part_id,
            "sku": item.sku,
            "source": item.source,
            "donor_id": item.donor_id,
        }
        for item in plan.allocations
    ]
    return {
        "report_schema_version": 1,
        "scenario": {
            "schema_version": scenario.schema_version,
            "name": scenario.name,
            "repair_count": len(scenario.repairs),
            "part_count": len(scenario.stock) + sum(len(donor.parts) for donor in scenario.donors),
            "limits": {
                "max_teardowns": scenario.limits.max_teardowns,
                "max_teardown_minutes": scenario.limits.max_teardown_minutes,
            },
        },
        "result": {
            "status": plan.status,
            "optimal": plan.optimal,
            "total_score": plan.total_score,
            "completed_count": len(plan.completed),
            "preserve_score_lost": plan.preserve_score,
            "teardown_minutes": plan.teardown_minutes,
            "donor_count": len(plan.teardowns),
            "teardowns": list(plan.teardowns),
        },
        "search": {"max_nodes": max_nodes, "nodes_visited": plan.nodes},
        "completed": [
            {
                "repair_id": item.repair_id,
                "score": item.score,
                "allocations": [
                    allocation
                    for allocation in allocations
                    if allocation["repair_id"] == item.repair_id
                ],
            }
            for item in plan.completed
        ],
        "unresolved": [
            {
                "repair_id": item.repair_id,
                "reasons": list(item.reasons),
                "missing_need_ids": list(item.missing_need_ids),
                "blocking_part_ids": list(item.blocking_part_ids),
                "blocking_donor_ids": list(item.blocking_donor_ids),
            }
            for item in plan.unresolved
        ],
        "allocations": allocations,
    }


def _csv_cell(value: str | None) -> str:
    text = "" if value is None else value
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


def _write_csv(path: Path, allocations: tuple[Allocation, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {
                "repair_id": _csv_cell(item.repair_id),
                "need_id": _csv_cell(item.need_id),
                "part_id": _csv_cell(item.part_id),
                "sku": _csv_cell(item.sku),
                "source": _csv_cell(item.source),
                "donor_id": _csv_cell(item.donor_id),
            }
            for item in allocations
        )


def _cell(value: object) -> str:
    return escape("" if value is None else str(value))


def _render_html(scenario: Scenario, plan: Plan) -> str:
    allocation_rows = (
        "\n".join(
            "<tr>"
            f"<td>{_cell(item.repair_id)}</td>"
            f"<td>{_cell(item.need_id)}</td>"
            f"<td>{_cell(item.part_id)}</td>"
            f"<td>{_cell(item.sku)}</td>"
            f"<td>{_cell(item.source)}</td>"
            f"<td>{_cell(item.donor_id)}</td>"
            "</tr>"
            for item in plan.allocations
        )
        or '<tr><td colspan="6">No parts allocated.</td></tr>'
    )
    unresolved_rows = (
        "\n".join(
            "<tr>"
            f"<td>{_cell(item.repair_id)}</td>"
            f"<td>{_cell(', '.join(item.reasons))}</td>"
            f"<td>{_cell(', '.join(item.missing_need_ids))}</td>"
            f"<td>{_cell(', '.join(item.blocking_part_ids))}</td>"
            f"<td>{_cell(', '.join(item.blocking_donor_ids))}</td>"
            "</tr>"
            for item in plan.unresolved
        )
        or '<tr><td colspan="5">No unresolved repairs.</td></tr>'
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>FixYield report - {_cell(scenario.name)}</title>
  <style>
    body {{
      color: #17221b;
      background: #f5f1e8;
      font: 16px/1.5 system-ui, sans-serif;
      margin: 0 auto;
      max-width: 1100px;
      padding: 2rem;
    }}
    h1, h2 {{ color: #234d38; }}
    .summary {{ display: flex; flex-wrap: wrap; gap: .75rem; margin: 1rem 0 2rem; }}
    .metric {{
      background: #fff;
      border: 1px solid #cad5cc;
      border-radius: .4rem;
      padding: .7rem 1rem;
    }}
    table {{ background: #fff; border-collapse: collapse; margin-bottom: 2rem; width: 100%; }}
    th, td {{ border: 1px solid #cad5cc; padding: .55rem; text-align: left; vertical-align: top; }}
    th {{ background: #e2eadf; }}
    code {{ font-family: ui-monospace, monospace; }}
  </style>
</head>
<body>
  <main>
    <h1>{_cell(scenario.name)}</h1>
    <p>
      FixYield decision-support report. A qualified person must approve every
      teardown and repair.
    </p>
    <section class="summary" aria-label="Plan summary">
      <div class="metric"><strong>Status</strong><br><code>{_cell(plan.status)}</code></div>
      <div class="metric">
        <strong>Completed</strong><br>{len(plan.completed)} / {len(scenario.repairs)}
      </div>
      <div class="metric"><strong>Total score</strong><br>{plan.total_score}</div>
      <div class="metric"><strong>Donors opened</strong><br>{len(plan.teardowns)}</div>
      <div class="metric"><strong>Teardown minutes</strong><br>{plan.teardown_minutes}</div>
    </section>
    <h2>Allocations</h2>
    <table>
      <thead><tr><th>Repair</th><th>Need</th><th>Part</th><th>SKU</th><th>Source</th><th>Donor</th></tr></thead>
      <tbody>{allocation_rows}</tbody>
    </table>
    <h2>Unresolved repairs</h2>
    <table>
      <thead><tr>
        <th>Repair</th><th>Reasons</th><th>Missing needs</th>
        <th>Blocking parts</th><th>Blocking donors</th>
      </tr></thead>
      <tbody>{unresolved_rows}</tbody>
    </table>
  </main>
</body>
</html>
"""


def write_reports(output: Path, scenario: Scenario, plan: Plan, *, max_nodes: int) -> None:
    """Write all reports atomically without replacing an existing path."""

    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))
    try:
        document = plan_document(scenario, plan, max_nodes=max_nodes)
        (temporary / "report.json").write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        _write_csv(temporary / "allocations.csv", plan.allocations)
        (temporary / "report.html").write_text(_render_html(scenario, plan), encoding="utf-8")
        try:
            temporary.rename(output)
        except FileExistsError as error:
            raise FileExistsError(f"output already exists: {output}") from error
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from fixyield.cli import MAX_INPUT_BYTES, main


def scenario(
    *,
    name: str = "Repair Cafe",
    repairs: list[dict[str, Any]] | None = None,
    stock: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "name": name,
        "limits": {"max_teardowns": 1, "max_teardown_minutes": 30},
        "repairs": repairs
        if repairs is not None
        else [
            {
                "id": "radio",
                "score": 8,
                "needs": [{"id": "speaker", "accepts": ["speaker/40mm"]}],
            }
        ],
        "stock": stock if stock is not None else [{"id": "speaker-stock", "sku": "speaker/40mm"}],
        "donors": [],
    }


def write_scenario(path: Path, raw: dict[str, Any]) -> None:
    path.write_text(json.dumps(raw), encoding="utf-8")


def test_version_command(capsys: Any) -> None:
    assert main(["version"]) == 0
    assert capsys.readouterr().out == "fixyield 0.1.0\n"


def test_validate_command_reads_without_writing(tmp_path: Path, capsys: Any) -> None:
    source = tmp_path / "scenario.json"
    write_scenario(source, scenario())

    assert main(["validate", str(source)]) == 0

    captured = capsys.readouterr()
    assert captured.out == "valid: Repair Cafe (1 repairs, 1 parts)\n"
    assert captured.err == ""
    assert list(tmp_path.iterdir()) == [source]


def test_plan_writes_json_csv_and_escaped_html(tmp_path: Path, capsys: Any) -> None:
    source = tmp_path / "scenario.json"
    output = tmp_path / "report"
    write_scenario(source, scenario(name="<Cafe & Co>"))

    assert main(["plan", str(source), "--output", str(output)]) == 0

    assert sorted(path.name for path in output.iterdir()) == [
        "allocations.csv",
        "report.html",
        "report.json",
    ]
    document = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert document["scenario"]["name"] == "<Cafe & Co>"
    assert document["result"]["status"] == "optimal"
    assert document["result"]["completed_count"] == 1
    assert document["allocations"] == [
        {
            "donor_id": None,
            "need_id": "speaker",
            "part_id": "speaker-stock",
            "repair_id": "radio",
            "sku": "speaker/40mm",
            "source": "stock",
        }
    ]
    csv_text = (output / "allocations.csv").read_text(encoding="utf-8")
    assert csv_text.splitlines() == [
        "repair_id,need_id,part_id,sku,source,donor_id",
        "radio,speaker,speaker-stock,speaker/40mm,stock,",
    ]
    html_text = (output / "report.html").read_text(encoding="utf-8")
    assert "&lt;Cafe &amp; Co&gt;" in html_text
    assert "<Cafe & Co>" not in html_text
    assert "optimal: 1/1 repairs, score 8" in capsys.readouterr().out


def test_csv_prefixes_spreadsheet_formula_cells(tmp_path: Path) -> None:
    source = tmp_path / "scenario.json"
    output = tmp_path / "report"
    write_scenario(
        source,
        scenario(
            repairs=[
                {
                    "id": "=repair",
                    "score": 8,
                    "needs": [{"id": "+speaker", "accepts": ["@speaker"]}],
                }
            ],
            stock=[{"id": "-part", "sku": "@speaker"}],
        ),
    )

    assert main(["plan", str(source), "--output", str(output)]) == 0

    with (output / "allocations.csv").open(encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))
    assert row == {
        "repair_id": "'=repair",
        "need_id": "'+speaker",
        "part_id": "'-part",
        "sku": "'@speaker",
        "source": "stock",
        "donor_id": "",
    }
    document = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert document["allocations"][0]["repair_id"] == "=repair"


def test_plan_refuses_to_overwrite_an_existing_output(tmp_path: Path, capsys: Any) -> None:
    source = tmp_path / "scenario.json"
    output = tmp_path / "report"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("user data", encoding="utf-8")
    write_scenario(source, scenario())

    assert main(["plan", str(source), "--output", str(output)]) == 2

    assert marker.read_text(encoding="utf-8") == "user data"
    assert sorted(path.name for path in output.iterdir()) == ["keep.txt"]
    assert "output already exists" in capsys.readouterr().err


def test_no_repairs_writes_diagnostics_and_returns_one(tmp_path: Path, capsys: Any) -> None:
    source = tmp_path / "scenario.json"
    output = tmp_path / "report"
    write_scenario(
        source,
        scenario(
            repairs=[
                {
                    "id": "camera",
                    "score": 3,
                    "needs": [{"id": "lens", "accepts": ["lens/rare"]}],
                }
            ],
            stock=[],
        ),
    )

    assert main(["plan", str(source), "--output", str(output)]) == 1

    document = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert document["result"]["status"] == "no_repairs"
    assert document["unresolved"][0]["reasons"] == ["no_compatible_part"]
    assert "no_repairs: 0/1 repairs" in capsys.readouterr().out


def test_node_limit_never_claims_optimal(tmp_path: Path, capsys: Any) -> None:
    source = tmp_path / "scenario.json"
    output = tmp_path / "report"
    write_scenario(source, scenario())

    assert (
        main(
            [
                "plan",
                str(source),
                "--output",
                str(output),
                "--max-nodes",
                "1",
            ]
        )
        == 1
    )

    document = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert document["result"]["status"] == "incomplete"
    assert document["result"]["optimal"] is False
    assert document["search"] == {"max_nodes": 1, "nodes_visited": 1}
    assert "incomplete" in capsys.readouterr().out


def test_invalid_and_oversized_inputs_return_two(tmp_path: Path, capsys: Any) -> None:
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{", encoding="utf-8")

    assert main(["validate", str(invalid)]) == 2
    assert "invalid JSON" in capsys.readouterr().err

    oversized = tmp_path / "oversized.json"
    oversized.write_bytes(b" " * (MAX_INPUT_BYTES + 1))

    assert main(["validate", str(oversized)]) == 2
    assert "exceeds" in capsys.readouterr().err

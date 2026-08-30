from __future__ import annotations

import json
from pathlib import Path

import pytest

from fixyield.model import parse_scenario
from fixyield.solver import solve

ROOT = Path(__file__).parents[1]


@pytest.mark.parametrize(
    ("filename", "status", "score", "completed", "teardowns"),
    [
        (
            "repair-cafe.json",
            "optimal",
            22,
            ("lamp-087", "radio-214", "toy-301"),
            ("donor-radio-a",),
        ),
        ("no-compatible-part.json", "no_repairs", 0, (), ()),
    ],
)
def test_published_examples_have_stable_outcomes(
    filename: str,
    status: str,
    score: int,
    completed: tuple[str, ...],
    teardowns: tuple[str, ...],
) -> None:
    raw = json.loads((ROOT / "examples" / filename).read_text(encoding="utf-8"))

    plan = solve(parse_scenario(raw))

    assert plan.status == status
    assert plan.total_score == score
    assert tuple(item.repair_id for item in plan.completed) == completed
    assert plan.teardowns == teardowns

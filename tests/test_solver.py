from __future__ import annotations

import re
from typing import Any

import pytest

from fixyield.model import ScenarioError, parse_scenario
from fixyield.solver import solve


def scenario(
    *,
    repairs: list[dict[str, Any]],
    stock: list[dict[str, Any]] | None = None,
    donors: list[dict[str, Any]] | None = None,
    max_teardowns: int = 2,
    max_teardown_minutes: int = 120,
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "name": "bench batch",
        "limits": {
            "max_teardowns": max_teardowns,
            "max_teardown_minutes": max_teardown_minutes,
        },
        "repairs": repairs,
        "stock": stock or [],
        "donors": donors or [],
    }


def repair(repair_id: str, score: int, **needs: list[str]) -> dict[str, Any]:
    return {
        "id": repair_id,
        "score": score,
        "needs": [
            {"id": need_id, "accepts": accepted_skus} for need_id, accepted_skus in needs.items()
        ],
    }


def donor(
    donor_id: str,
    *,
    preserve_score: int,
    teardown_minutes: int,
    parts: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        "id": donor_id,
        "preserve_score": preserve_score,
        "teardown_minutes": teardown_minutes,
        "parts": parts,
    }


def test_parse_scenario_builds_typed_immutable_contract() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[repair("phone-a", 10, display=["screen/a", "screen/b"])],
            stock=[{"id": "stock-screen", "sku": "screen/a"}],
        )
    )

    assert parsed.name == "bench batch"
    assert parsed.limits.max_teardowns == 2
    assert parsed.repairs[0].needs[0].accepts == ("screen/a", "screen/b")
    assert parsed.stock[0].id == "stock-screen"

    with pytest.raises(AttributeError):
        parsed.name = "changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (
            lambda raw: raw["repairs"][0].update({"priority": 3}),
            "repairs[0]: unknown field(s): priority",
        ),
        (
            lambda raw: raw["repairs"][0].update({"score": True}),
            "repairs[0].score: expected an integer",
        ),
        (
            lambda raw: raw["repairs"][0]["needs"][0].update({"accepts": ["screen/a", "screen/a"]}),
            "repairs[0].needs[0].accepts: values must be unique",
        ),
        (
            lambda raw: raw["stock"].append({"id": "donor-part", "sku": "screen/a"}),
            "part id 'donor-part' is duplicated",
        ),
    ],
)
def test_parse_scenario_rejects_ambiguous_boundary_data(mutate: Any, message: str) -> None:
    raw = scenario(
        repairs=[repair("phone-a", 10, display=["screen/a"])],
        donors=[
            donor(
                "donor-a",
                preserve_score=1,
                teardown_minutes=5,
                parts=[{"id": "donor-part", "sku": "screen/a"}],
            )
        ],
    )
    mutate(raw)

    with pytest.raises(ScenarioError, match=re.escape(message)):
        parse_scenario(raw)


def test_solver_chooses_global_repair_value_over_greedy_first_job() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[
                repair("urgent-combo", 9, display=["screen"], battery=["battery"]),
                repair("screen-only", 5, display=["screen"]),
                repair("battery-only", 5, battery=["battery"]),
            ],
            stock=[
                {"id": "screen-1", "sku": "screen"},
                {"id": "battery-1", "sku": "battery"},
            ],
        )
    )

    result = solve(parsed)

    assert result.status == "optimal"
    assert result.total_score == 10
    assert [item.repair_id for item in result.completed] == [
        "battery-only",
        "screen-only",
    ]
    assert {allocation.part_id for allocation in result.allocations} == {
        "battery-1",
        "screen-1",
    }


def test_solver_charges_a_shared_donor_once() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[
                repair("phone-display", 6, display=["screen/a"]),
                repair("phone-battery", 5, battery=["battery/a"]),
            ],
            donors=[
                donor(
                    "donor-a",
                    preserve_score=4,
                    teardown_minutes=30,
                    parts=[
                        {"id": "screen-1", "sku": "screen/a"},
                        {"id": "battery-1", "sku": "battery/a"},
                    ],
                )
            ],
            max_teardowns=1,
            max_teardown_minutes=30,
        )
    )

    result = solve(parsed)

    assert result.status == "optimal"
    assert result.total_score == 11
    assert result.teardowns == ("donor-a",)
    assert result.preserve_score == 4
    assert result.teardown_minutes == 30
    assert {allocation.donor_id for allocation in result.allocations} == {"donor-a"}


def test_solver_uses_lexicographic_cost_objective_and_stable_ties() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[repair("phone-a", 7, display=["screen/a"])],
            stock=[
                {"id": "stock-b", "sku": "screen/a"},
                {"id": "stock-a", "sku": "screen/a"},
            ],
            donors=[
                donor(
                    "cheap-to-keep",
                    preserve_score=3,
                    teardown_minutes=40,
                    parts=[{"id": "donor-screen", "sku": "screen/a"}],
                )
            ],
        )
    )

    result = solve(parsed)

    assert result.allocations[0].part_id == "stock-a"
    assert result.teardowns == ()
    assert result.preserve_score == 0

    donor_only = parse_scenario(
        scenario(
            repairs=[repair("phone-a", 7, display=["screen/a"])],
            donors=[
                donor(
                    "fast-expensive",
                    preserve_score=9,
                    teardown_minutes=5,
                    parts=[{"id": "part-fast", "sku": "screen/a"}],
                ),
                donor(
                    "slow-low-loss",
                    preserve_score=3,
                    teardown_minutes=40,
                    parts=[{"id": "part-slow", "sku": "screen/a"}],
                ),
            ],
        )
    )
    donor_result = solve(donor_only)

    assert donor_result.teardowns == ("slow-low-loss",)
    assert donor_result.preserve_score == 3
    assert donor_result.teardown_minutes == 40


def test_solver_explains_missing_scarce_and_teardown_blockers() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[
                repair("high", 10, display=["screen/a"]),
                repair("low", 2, display=["screen/a"]),
                repair("missing", 1, camera=["camera/never"]),
                repair("donor-blocked", 1, battery=["battery/a"]),
            ],
            stock=[{"id": "screen-1", "sku": "screen/a"}],
            donors=[
                donor(
                    "donor-a",
                    preserve_score=1,
                    teardown_minutes=5,
                    parts=[{"id": "battery-1", "sku": "battery/a"}],
                )
            ],
            max_teardowns=0,
            max_teardown_minutes=0,
        )
    )

    result = solve(parsed)
    unresolved = {item.repair_id: item for item in result.unresolved}

    assert [item.repair_id for item in result.completed] == ["high"]
    assert unresolved["low"].reasons == ("candidate_parts_allocated",)
    assert unresolved["low"].blocking_part_ids == ("screen-1",)
    assert unresolved["missing"].reasons == ("no_compatible_part",)
    assert unresolved["missing"].missing_need_ids == ("camera",)
    assert unresolved["donor-blocked"].reasons == (
        "teardown_limit",
        "teardown_minutes_limit",
    )
    assert unresolved["donor-blocked"].blocking_donor_ids == ("donor-a",)


def test_solver_reports_insufficient_distinct_parts() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[
                repair(
                    "two-speakers",
                    4,
                    left=["speaker/a"],
                    right=["speaker/a"],
                )
            ],
            stock=[{"id": "speaker-1", "sku": "speaker/a"}],
        )
    )

    result = solve(parsed)

    assert result.status == "no_repairs"
    assert result.unresolved[0].reasons == ("insufficient_distinct_parts",)


def test_solver_explains_multi_donor_teardown_blockers() -> None:
    count_blocked = solve(
        parse_scenario(
            scenario(
                repairs=[repair("two-donors", 4, left=["left"], right=["right"])],
                donors=[
                    donor(
                        "donor-left",
                        preserve_score=0,
                        teardown_minutes=4,
                        parts=[{"id": "left-1", "sku": "left"}],
                    ),
                    donor(
                        "donor-right",
                        preserve_score=0,
                        teardown_minutes=4,
                        parts=[{"id": "right-1", "sku": "right"}],
                    ),
                ],
                max_teardowns=1,
                max_teardown_minutes=20,
            )
        )
    )
    assert count_blocked.unresolved[0].reasons == ("teardown_limit",)

    minutes_blocked = solve(
        parse_scenario(
            scenario(
                repairs=[repair("too-slow", 4, left=["left"], right=["right"])],
                donors=[
                    donor(
                        "donor-left",
                        preserve_score=0,
                        teardown_minutes=6,
                        parts=[{"id": "left-1", "sku": "left"}],
                    ),
                    donor(
                        "donor-right",
                        preserve_score=0,
                        teardown_minutes=6,
                        parts=[{"id": "right-1", "sku": "right"}],
                    ),
                ],
                max_teardowns=2,
                max_teardown_minutes=10,
            )
        )
    )
    assert minutes_blocked.unresolved[0].reasons == ("teardown_minutes_limit",)

    interacting_limits = solve(
        parse_scenario(
            scenario(
                repairs=[repair("tradeoff", 4, left=["left"], right=["right"])],
                donors=[
                    donor(
                        "donor-slow",
                        preserve_score=0,
                        teardown_minutes=12,
                        parts=[
                            {"id": "slow-left", "sku": "left"},
                            {"id": "slow-right", "sku": "right"},
                        ],
                    ),
                    donor(
                        "donor-left",
                        preserve_score=0,
                        teardown_minutes=4,
                        parts=[{"id": "left-1", "sku": "left"}],
                    ),
                    donor(
                        "donor-right",
                        preserve_score=0,
                        teardown_minutes=4,
                        parts=[{"id": "right-1", "sku": "right"}],
                    ),
                ],
                max_teardowns=1,
                max_teardown_minutes=10,
            )
        )
    )
    assert interacting_limits.unresolved[0].reasons == (
        "teardown_limit",
        "teardown_minutes_limit",
    )


def test_node_budget_never_masquerades_as_optimal() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[
                repair("phone-a", 3, display=["screen/a"]),
                repair("phone-b", 2, display=["screen/a"]),
            ],
            stock=[{"id": "screen-1", "sku": "screen/a"}],
        )
    )

    result = solve(parsed, max_nodes=1)

    assert result.status == "incomplete"
    assert result.optimal is False
    assert result.nodes == 1
    assert {item.reasons for item in result.unresolved} == {("search_incomplete",)}


def test_max_nodes_must_be_positive() -> None:
    parsed = parse_scenario(
        scenario(
            repairs=[repair("phone-a", 3, display=["screen/a"])],
            stock=[{"id": "screen-1", "sku": "screen/a"}],
        )
    )

    with pytest.raises(ValueError, match="max_nodes must be positive"):
        solve(parsed, max_nodes=0)

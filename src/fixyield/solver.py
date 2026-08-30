"""Exact bounded donor-part allocation for FixYield."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache

from fixyield.model import Donor, Need, Part, Repair, Scenario

DEFAULT_MAX_NODES = 1_000_000


@dataclass(frozen=True, slots=True)
class Allocation:
    repair_id: str
    need_id: str
    part_id: str
    sku: str
    source: str
    donor_id: str | None


@dataclass(frozen=True, slots=True)
class CompletedRepair:
    repair_id: str
    score: int


@dataclass(frozen=True, slots=True)
class UnresolvedRepair:
    repair_id: str
    reasons: tuple[str, ...]
    missing_need_ids: tuple[str, ...] = ()
    blocking_part_ids: tuple[str, ...] = ()
    blocking_donor_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Plan:
    status: str
    optimal: bool
    total_score: int
    completed: tuple[CompletedRepair, ...]
    unresolved: tuple[UnresolvedRepair, ...]
    allocations: tuple[Allocation, ...]
    teardowns: tuple[str, ...]
    preserve_score: int
    teardown_minutes: int
    nodes: int


@dataclass(frozen=True, slots=True)
class _State:
    score: int
    completed: tuple[CompletedRepair, ...]
    allocations: tuple[Allocation, ...]
    used_parts: int
    active_donors: int
    preserve_score: int
    teardown_minutes: int


@dataclass(slots=True)
class _Budget:
    maximum: int
    nodes: int = 0
    limited: bool = False

    def tick(self) -> bool:
        if self.nodes >= self.maximum:
            self.limited = True
            return False
        self.nodes += 1
        return True


def _objective(state: _State) -> tuple[int, int, int, int, int]:
    return (
        state.score,
        len(state.completed),
        -state.preserve_score,
        -state.teardown_minutes,
        -state.active_donors.bit_count(),
    )


def _tie_key(state: _State) -> tuple[tuple[str, str, str], ...]:
    return tuple(sorted((item.repair_id, item.need_id, item.part_id) for item in state.allocations))


def _is_better(candidate: _State, incumbent: _State) -> bool:
    candidate_objective = _objective(candidate)
    incumbent_objective = _objective(incumbent)
    if candidate_objective != incumbent_objective:
        return candidate_objective > incumbent_objective
    return _tie_key(candidate) < _tie_key(incumbent)


def _allocation_states(
    *,
    repair: Repair,
    state: _State,
    scenario: Scenario,
    parts: tuple[Part, ...],
    candidates: dict[tuple[str, str], tuple[int, ...]],
    donor_by_id: dict[str, Donor],
    donor_bits: dict[str, int],
    budget: _Budget,
) -> Iterator[_State]:
    ordered_needs = tuple(
        sorted(
            repair.needs,
            key=lambda need: (len(candidates[(repair.id, need.id)]), need.id),
        )
    )

    def walk(
        index: int,
        used_parts: int,
        active_donors: int,
        preserve_score: int,
        teardown_minutes: int,
        allocations: tuple[Allocation, ...],
    ) -> Iterator[_State]:
        if not budget.tick():
            return
        if index == len(ordered_needs):
            yield _State(
                score=state.score + repair.score,
                completed=(
                    *state.completed,
                    CompletedRepair(repair_id=repair.id, score=repair.score),
                ),
                allocations=state.allocations + allocations,
                used_parts=used_parts,
                active_donors=active_donors,
                preserve_score=preserve_score,
                teardown_minutes=teardown_minutes,
            )
            return

        need = ordered_needs[index]
        for part_index in candidates[(repair.id, need.id)]:
            part = parts[part_index]
            part_mask = 1 << part_index
            if used_parts & part_mask:
                continue
            next_donors = active_donors
            next_preserve = preserve_score
            next_minutes = teardown_minutes
            donor_id = part.donor_id
            if donor_id is not None:
                donor_mask = donor_bits[donor_id]
                if not active_donors & donor_mask:
                    donor = donor_by_id[donor_id]
                    next_donors |= donor_mask
                    next_preserve += donor.preserve_score
                    next_minutes += donor.teardown_minutes
                    if next_donors.bit_count() > scenario.limits.max_teardowns:
                        continue
                    if next_minutes > scenario.limits.max_teardown_minutes:
                        continue
            yield from walk(
                index + 1,
                used_parts | part_mask,
                next_donors,
                next_preserve,
                next_minutes,
                (
                    *allocations,
                    Allocation(
                        repair_id=repair.id,
                        need_id=need.id,
                        part_id=part.id,
                        sku=part.sku,
                        source="donor" if part.donor_id is not None else "stock",
                        donor_id=part.donor_id,
                    ),
                ),
            )
            if budget.limited:
                return

    yield from walk(
        0,
        state.used_parts,
        state.active_donors,
        state.preserve_score,
        state.teardown_minutes,
        (),
    )


def _has_distinct_parts(needs: tuple[Need, ...], parts: tuple[Part, ...]) -> bool:
    candidates = tuple(
        tuple(index for index, part in enumerate(parts) if part.sku in need.accepts)
        for need in needs
    )
    ordered = sorted(candidates, key=len)

    def match(index: int, used: int) -> bool:
        if index == len(ordered):
            return True
        return any(
            not used & (1 << part_index) and match(index + 1, used | (1 << part_index))
            for part_index in ordered[index]
        )

    return match(0, 0)


def _can_allocate_with_limits(
    *,
    repair: Repair,
    parts: tuple[Part, ...],
    donor_by_id: dict[str, Donor],
    active_donor_ids: frozenset[str],
    teardown_minutes: int,
    max_teardowns: int | None,
    max_teardown_minutes: int | None,
) -> bool:
    candidate_sets = [
        (
            need.id,
            tuple(index for index, part in enumerate(parts) if part.sku in need.accepts),
        )
        for need in repair.needs
    ]
    ordered = tuple(
        candidates
        for _, candidates in sorted(candidate_sets, key=lambda item: (len(item[1]), item[0]))
    )

    @cache
    def match(index: int, used_parts: int, new_donors: frozenset[str]) -> bool:
        if index == len(ordered):
            return True
        for part_index in ordered[index]:
            part_mask = 1 << part_index
            if used_parts & part_mask:
                continue
            next_donors = new_donors
            donor_id = parts[part_index].donor_id
            if donor_id is not None and donor_id not in active_donor_ids:
                next_donors = new_donors | {donor_id}
            if (
                max_teardowns is not None
                and len(active_donor_ids) + len(next_donors) > max_teardowns
            ):
                continue
            if max_teardown_minutes is not None and (
                teardown_minutes + sum(donor_by_id[item].teardown_minutes for item in next_donors)
                > max_teardown_minutes
            ):
                continue
            if match(index + 1, used_parts | part_mask, next_donors):
                return True
        return False

    return match(0, 0, frozenset())


def _diagnose(
    *,
    repair: Repair,
    scenario: Scenario,
    parts: tuple[Part, ...],
    used_part_ids: frozenset[str],
    active_donor_ids: frozenset[str],
    teardown_minutes: int,
    search_limited: bool,
) -> UnresolvedRepair:
    candidate_parts = {
        need.id: tuple(part for part in parts if part.sku in need.accepts) for need in repair.needs
    }
    missing = tuple(sorted(need.id for need in repair.needs if not candidate_parts[need.id]))
    if missing:
        return UnresolvedRepair(
            repair_id=repair.id,
            reasons=("no_compatible_part",),
            missing_need_ids=missing,
        )
    if not _has_distinct_parts(repair.needs, parts):
        return UnresolvedRepair(
            repair_id=repair.id,
            reasons=("insufficient_distinct_parts",),
        )

    remaining_parts = tuple(part for part in parts if part.id not in used_part_ids)
    if not _has_distinct_parts(repair.needs, remaining_parts):
        blocking = tuple(
            sorted(
                {
                    part.id
                    for candidates_for_need in candidate_parts.values()
                    for part in candidates_for_need
                    if part.id in used_part_ids
                }
            )
        )
        return UnresolvedRepair(
            repair_id=repair.id,
            reasons=("candidate_parts_allocated",),
            blocking_part_ids=blocking,
        )

    inactive_donors = {
        part.donor_id
        for candidates_for_need in candidate_parts.values()
        for part in candidates_for_need
        if part.id not in used_part_ids
        and part.donor_id is not None
        and part.donor_id not in active_donor_ids
    }
    donor_by_id = {donor.id: donor for donor in scenario.donors}
    if _can_allocate_with_limits(
        repair=repair,
        parts=remaining_parts,
        donor_by_id=donor_by_id,
        active_donor_ids=active_donor_ids,
        teardown_minutes=teardown_minutes,
        max_teardowns=scenario.limits.max_teardowns,
        max_teardown_minutes=scenario.limits.max_teardown_minutes,
    ):
        return UnresolvedRepair(
            repair_id=repair.id,
            reasons=("search_incomplete" if search_limited else "not_selected_by_objective",),
        )

    count_feasible = _can_allocate_with_limits(
        repair=repair,
        parts=remaining_parts,
        donor_by_id=donor_by_id,
        active_donor_ids=active_donor_ids,
        teardown_minutes=teardown_minutes,
        max_teardowns=scenario.limits.max_teardowns,
        max_teardown_minutes=None,
    )
    minutes_feasible = _can_allocate_with_limits(
        repair=repair,
        parts=remaining_parts,
        donor_by_id=donor_by_id,
        active_donor_ids=active_donor_ids,
        teardown_minutes=teardown_minutes,
        max_teardowns=None,
        max_teardown_minutes=scenario.limits.max_teardown_minutes,
    )
    reasons: list[str] = []
    if not count_feasible:
        reasons.append("teardown_limit")
    if not minutes_feasible:
        reasons.append("teardown_minutes_limit")
    if not reasons:
        reasons.extend(("teardown_limit", "teardown_minutes_limit"))
    return UnresolvedRepair(
        repair_id=repair.id,
        reasons=tuple(reasons),
        blocking_donor_ids=tuple(sorted(inactive_donors)),
    )


def solve(scenario: Scenario, *, max_nodes: int = DEFAULT_MAX_NODES) -> Plan:
    """Find the exact best plan unless the explicit search budget is exhausted."""

    if max_nodes <= 0:
        raise ValueError("max_nodes must be positive")

    parts = tuple(
        sorted(
            scenario.stock + tuple(part for donor in scenario.donors for part in donor.parts),
            key=lambda part: part.id,
        )
    )
    donor_by_id = {donor.id: donor for donor in scenario.donors}
    donor_bits = {
        donor.id: 1 << index
        for index, donor in enumerate(sorted(scenario.donors, key=lambda item: item.id))
    }
    candidates = {
        (repair.id, need.id): tuple(
            index for index, part in enumerate(parts) if part.sku in need.accepts
        )
        for repair in scenario.repairs
        for need in repair.needs
    }
    repairs = tuple(sorted(scenario.repairs, key=lambda item: (-item.score, item.id)))
    remaining_scores = [0] * (len(repairs) + 1)
    for index in range(len(repairs) - 1, -1, -1):
        remaining_scores[index] = remaining_scores[index + 1] + repairs[index].score

    empty = _State(
        score=0,
        completed=(),
        allocations=(),
        used_parts=0,
        active_donors=0,
        preserve_score=0,
        teardown_minutes=0,
    )
    best = empty
    budget = _Budget(maximum=max_nodes)

    def search(index: int, state: _State) -> None:
        nonlocal best
        if not budget.tick():
            return
        if _is_better(state, best):
            best = state
        if index == len(repairs):
            return
        if state.score + remaining_scores[index] < best.score:
            return

        repair = repairs[index]
        for included in _allocation_states(
            repair=repair,
            state=state,
            scenario=scenario,
            parts=parts,
            candidates=candidates,
            donor_by_id=donor_by_id,
            donor_bits=donor_bits,
            budget=budget,
        ):
            search(index + 1, included)
            if budget.limited:
                return
        search(index + 1, state)

    search(0, empty)

    completed = tuple(sorted(best.completed, key=lambda item: item.repair_id))
    allocations = tuple(
        sorted(
            best.allocations,
            key=lambda item: (item.repair_id, item.need_id, item.part_id),
        )
    )
    completed_ids = {item.repair_id for item in completed}
    used_part_ids = frozenset(item.part_id for item in allocations)
    active_donor_ids = frozenset(
        donor_id for donor_id in (item.donor_id for item in allocations) if donor_id
    )
    unresolved = tuple(
        _diagnose(
            repair=repair,
            scenario=scenario,
            parts=parts,
            used_part_ids=used_part_ids,
            active_donor_ids=active_donor_ids,
            teardown_minutes=best.teardown_minutes,
            search_limited=budget.limited,
        )
        for repair in sorted(scenario.repairs, key=lambda item: item.id)
        if repair.id not in completed_ids
    )

    if budget.limited:
        status = "incomplete"
        optimal = False
    elif completed:
        status = "optimal"
        optimal = True
    else:
        status = "no_repairs"
        optimal = True
    return Plan(
        status=status,
        optimal=optimal,
        total_score=best.score,
        completed=completed,
        unresolved=unresolved,
        allocations=allocations,
        teardowns=tuple(sorted(active_donor_ids)),
        preserve_score=best.preserve_score,
        teardown_minutes=best.teardown_minutes,
        nodes=budget.nodes,
    )

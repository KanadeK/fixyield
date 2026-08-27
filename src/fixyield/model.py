"""Versioned, strict boundary model for FixYield scenarios."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

MAX_REPAIRS = 24
MAX_DONORS = 24
MAX_PARTS = 256
MAX_NEEDS_PER_REPAIR = 8
MAX_ACCEPTS_PER_NEED = 32
MAX_ID_LENGTH = 100
MAX_NAME_LENGTH = 200
MAX_SCORE = 1_000_000


class ScenarioError(ValueError):
    """The external scenario violates the versioned input contract."""


@dataclass(frozen=True, slots=True)
class Need:
    id: str
    accepts: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Repair:
    id: str
    score: int
    needs: tuple[Need, ...]


@dataclass(frozen=True, slots=True)
class Part:
    id: str
    sku: str
    donor_id: str | None


@dataclass(frozen=True, slots=True)
class Donor:
    id: str
    preserve_score: int
    teardown_minutes: int
    parts: tuple[Part, ...]


@dataclass(frozen=True, slots=True)
class Limits:
    max_teardowns: int
    max_teardown_minutes: int


@dataclass(frozen=True, slots=True)
class Scenario:
    schema_version: int
    name: str
    limits: Limits
    repairs: tuple[Repair, ...]
    stock: tuple[Part, ...]
    donors: tuple[Donor, ...]


def _object(
    value: object,
    path: str,
    *,
    fields: frozenset[str],
) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ScenarioError(f"{path}: expected an object")
    result = cast(dict[str, object], value)
    missing = sorted(fields - result.keys())
    if missing:
        raise ScenarioError(f"{path}: missing field(s): {', '.join(missing)}")
    unknown = sorted(result.keys() - fields)
    if unknown:
        raise ScenarioError(f"{path}: unknown field(s): {', '.join(unknown)}")
    return result


def _array(value: object, path: str) -> list[object]:
    if not isinstance(value, list):
        raise ScenarioError(f"{path}: expected an array")
    return cast(list[object], value)


def _string(value: object, path: str, *, max_length: int = MAX_ID_LENGTH) -> str:
    if not isinstance(value, str):
        raise ScenarioError(f"{path}: expected a string")
    if not value or value != value.strip():
        raise ScenarioError(f"{path}: must be non-empty without surrounding whitespace")
    if len(value) > max_length:
        raise ScenarioError(f"{path}: must be at most {max_length} characters")
    return value


def _integer(
    value: object,
    path: str,
    *,
    minimum: int,
    maximum: int = MAX_SCORE,
) -> int:
    if type(value) is not int:
        raise ScenarioError(f"{path}: expected an integer")
    result = value
    if not minimum <= result <= maximum:
        raise ScenarioError(f"{path}: must be between {minimum} and {maximum}")
    return result


def _unique(values: tuple[str, ...], path: str) -> None:
    if len(values) != len(set(values)):
        raise ScenarioError(f"{path}: values must be unique")


def _part(raw: object, path: str, *, donor_id: str | None) -> Part:
    data = _object(raw, path, fields=frozenset({"id", "sku"}))
    return Part(
        id=_string(data["id"], f"{path}.id"),
        sku=_string(data["sku"], f"{path}.sku"),
        donor_id=donor_id,
    )


def _need(raw: object, path: str) -> Need:
    data = _object(raw, path, fields=frozenset({"id", "accepts"}))
    accepted_raw = _array(data["accepts"], f"{path}.accepts")
    if not accepted_raw:
        raise ScenarioError(f"{path}.accepts: must contain at least one SKU")
    if len(accepted_raw) > MAX_ACCEPTS_PER_NEED:
        raise ScenarioError(f"{path}.accepts: must contain at most {MAX_ACCEPTS_PER_NEED} SKUs")
    accepts = tuple(
        _string(value, f"{path}.accepts[{index}]") for index, value in enumerate(accepted_raw)
    )
    _unique(accepts, f"{path}.accepts")
    return Need(id=_string(data["id"], f"{path}.id"), accepts=accepts)


def _repair(raw: object, path: str) -> Repair:
    data = _object(raw, path, fields=frozenset({"id", "score", "needs"}))
    needs_raw = _array(data["needs"], f"{path}.needs")
    if not needs_raw:
        raise ScenarioError(f"{path}.needs: must contain at least one need")
    if len(needs_raw) > MAX_NEEDS_PER_REPAIR:
        raise ScenarioError(f"{path}.needs: must contain at most {MAX_NEEDS_PER_REPAIR} needs")
    needs = tuple(_need(value, f"{path}.needs[{index}]") for index, value in enumerate(needs_raw))
    _unique(tuple(need.id for need in needs), f"{path}.needs[].id")
    return Repair(
        id=_string(data["id"], f"{path}.id"),
        score=_integer(data["score"], f"{path}.score", minimum=1),
        needs=needs,
    )


def _donor(raw: object, path: str) -> Donor:
    data = _object(
        raw,
        path,
        fields=frozenset({"id", "preserve_score", "teardown_minutes", "parts"}),
    )
    donor_id = _string(data["id"], f"{path}.id")
    parts_raw = _array(data["parts"], f"{path}.parts")
    parts = tuple(
        _part(value, f"{path}.parts[{index}]", donor_id=donor_id)
        for index, value in enumerate(parts_raw)
    )
    return Donor(
        id=donor_id,
        preserve_score=_integer(data["preserve_score"], f"{path}.preserve_score", minimum=0),
        teardown_minutes=_integer(data["teardown_minutes"], f"{path}.teardown_minutes", minimum=0),
        parts=parts,
    )


def parse_scenario(raw: object) -> Scenario:
    """Validate an untrusted JSON-compatible value and return typed data."""

    data = _object(
        raw,
        "scenario",
        fields=frozenset({"schema_version", "name", "limits", "repairs", "stock", "donors"}),
    )
    schema_version = _integer(data["schema_version"], "schema_version", minimum=1, maximum=1)
    limits_data = _object(
        data["limits"],
        "limits",
        fields=frozenset({"max_teardowns", "max_teardown_minutes"}),
    )
    limits = Limits(
        max_teardowns=_integer(limits_data["max_teardowns"], "limits.max_teardowns", minimum=0),
        max_teardown_minutes=_integer(
            limits_data["max_teardown_minutes"],
            "limits.max_teardown_minutes",
            minimum=0,
        ),
    )

    repairs_raw = _array(data["repairs"], "repairs")
    if not repairs_raw:
        raise ScenarioError("repairs: must contain at least one repair")
    if len(repairs_raw) > MAX_REPAIRS:
        raise ScenarioError(f"repairs: must contain at most {MAX_REPAIRS} repairs")
    repairs = tuple(_repair(value, f"repairs[{index}]") for index, value in enumerate(repairs_raw))
    _unique(tuple(repair.id for repair in repairs), "repairs[].id")

    stock_raw = _array(data["stock"], "stock")
    donors_raw = _array(data["donors"], "donors")
    if len(donors_raw) > MAX_DONORS:
        raise ScenarioError(f"donors: must contain at most {MAX_DONORS} donors")
    stock = tuple(
        _part(value, f"stock[{index}]", donor_id=None) for index, value in enumerate(stock_raw)
    )
    donors = tuple(_donor(value, f"donors[{index}]") for index, value in enumerate(donors_raw))
    _unique(tuple(donor.id for donor in donors), "donors[].id")

    all_parts = stock + tuple(part for donor_item in donors for part in donor_item.parts)
    if len(all_parts) > MAX_PARTS:
        raise ScenarioError(f"parts: must contain at most {MAX_PARTS} physical parts")
    part_ids: set[str] = set()
    for part in all_parts:
        if part.id in part_ids:
            raise ScenarioError(f"part id '{part.id}' is duplicated")
        part_ids.add(part.id)

    return Scenario(
        schema_version=schema_version,
        name=_string(data["name"], "name", max_length=MAX_NAME_LENGTH),
        limits=limits,
        repairs=repairs,
        stock=stock,
        donors=donors,
    )

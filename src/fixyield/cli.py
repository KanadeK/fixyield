"""Command-line boundary for FixYield."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from fixyield import __version__
from fixyield.model import Scenario, ScenarioError, parse_scenario
from fixyield.report import write_reports
from fixyield.solver import DEFAULT_MAX_NODES, solve

MAX_INPUT_BYTES = 2 * 1024 * 1024


class InputError(ValueError):
    """An input file cannot be interpreted as a FixYield scenario."""


def _positive_integer(value: str) -> int:
    try:
        result = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if result <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return result


def _load_scenario(path: Path) -> Scenario:
    size = path.stat().st_size
    if size > MAX_INPUT_BYTES:
        raise InputError(f"{path}: input size {size} bytes exceeds {MAX_INPUT_BYTES} bytes")
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError(f"{path}: input must be UTF-8") from error
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as error:
        raise InputError(
            f"{path}: invalid JSON at line {error.lineno}, column {error.colno}"
        ) from error
    return parse_scenario(raw)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fixyield",
        description="Plan bounded donor-part allocation for repair work.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("version", help="print the installed version")

    validate = commands.add_parser("validate", help="validate a scenario JSON file")
    validate.add_argument("input", type=Path)

    plan = commands.add_parser("plan", help="solve a scenario and write reports")
    plan.add_argument("input", type=Path)
    plan.add_argument("--output", type=Path, required=True)
    plan.add_argument(
        "--max-nodes",
        type=_positive_integer,
        default=DEFAULT_MAX_NODES,
        help=f"search-node budget (default: {DEFAULT_MAX_NODES})",
    )
    return parser


def _part_count(scenario: Scenario) -> int:
    return len(scenario.stock) + sum(len(donor.parts) for donor in scenario.donors)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its documented process exit code."""

    args = _parser().parse_args(argv)
    try:
        if args.command == "version":
            print(f"fixyield {__version__}")
            return 0

        scenario = _load_scenario(args.input)
        if args.command == "validate":
            print(
                f"valid: {scenario.name} "
                f"({len(scenario.repairs)} repairs, {_part_count(scenario)} parts)"
            )
            return 0

        result = solve(scenario, max_nodes=args.max_nodes)
        write_reports(args.output, scenario, result, max_nodes=args.max_nodes)
        print(
            f"{result.status}: {len(result.completed)}/{len(scenario.repairs)} "
            f"repairs, score {result.total_score}; reports: {args.output}"
        )
        return 0 if result.status == "optimal" else 1
    except (InputError, ScenarioError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

# FixYield contributor rules

## Product boundary

FixYield is an offline decision-support CLI. It allocates explicitly declared part instances to repair jobs and may recommend tearing down explicitly declared donor devices. It never infers electrical, mechanical, firmware, regulatory, or safety compatibility.

All teardown and repair decisions require qualified human review. Reports must retain the part IDs, accepted SKUs, donor IDs, resource limits, and unresolved reasons that support a recommendation.

## Commands

- Sync: `uv sync --locked --all-extras --dev`
- Focused test: `uv run pytest tests/test_solver.py -q`
- Full gate: `uv run python scripts/check.py`
- Example: `uv run fixyield plan examples/repair-cafe.json --out build/demo`

## Conventions

- Python 3.11+, strict mypy, Ruff, pytest, branch coverage at least 90%.
- Standard-library-only runtime; do not add a runtime dependency without a demonstrated need.
- Validate JSON and CLI input at the boundary, then trust typed internal models.
- Never guess compatibility from names, brands, models, or free text.
- Preserve deterministic ordering and stable report keys.
- Expected planning failures use documented diagnostics and exit codes; programming errors fail loudly.
- Never call a node-limited result optimal.
- Do not add a server, account system, database, GUI, marketplace integration, or automatic purchasing.


# Contributing to FixYield

FixYield welcomes focused bug reports, reproducible scenarios, documentation
corrections, and tested solver improvements.

## Development setup

```console
git clone https://github.com/KanadeK/fixyield.git
cd fixyield
uv sync --locked --all-extras --dev
uv run --no-sync python scripts/check.py
```

The full gate must end with `FIXYIELD_CHECK=PASS` before a pull request is ready.
For a fast test-only loop, run
`uv run --no-sync pytest -p no:cacheprovider --basetemp build/pytest -q`.

## Change rules

- Add or change behavior through a failing test first.
- Keep the standard-library-only runtime unless an accepted design decision says
  otherwise.
- Do not infer SKU compatibility from names or add silent fallbacks.
- Preserve deterministic output and the rule that incomplete search is never
  labelled optimal.
- Changes to input schema, report schema, objective order, or exit codes require
  an updated specification and an architecture decision record.
- Keep commits scoped; do not reformat unrelated files.

Bug reports should include the FixYield version, operating system, command,
small anonymized input, actual output, and expected output. Use the private
process in [`SECURITY.md`](SECURITY.md) for vulnerabilities.

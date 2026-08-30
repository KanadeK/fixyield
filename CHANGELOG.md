# Changelog

All notable changes are documented here. The project follows semantic
versioning.

## [0.1.0] - 2026-08-30

### Added

- Strict versioned JSON model for repairs, needs, stock, donors, and teardown
  limits.
- Deterministic bounded exact solver with lexicographic whole-session objective.
- Honest `optimal`, `no_repairs`, and `incomplete` search statuses.
- Actionable unresolved-repair diagnostics.
- `validate`, `plan`, and `version` commands with documented exit codes.
- Atomic JSON, CSV, and escaped offline HTML report generation.
- Tested realistic and failure-path examples.
- Locked development environment, multi-platform CI, release automation, and
  clean-wheel acceptance gate.

### Security

- Neutralized spreadsheet-formula prefixes in CSV exports while preserving
  exact source values in JSON.

[0.1.0]: https://github.com/KanadeK/fixyield/releases/tag/v0.1.0

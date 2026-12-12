# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with secondary CalVer release tracking (`YYYY.MM.DD.N`).

## [1.1.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.1.1] - 2026-12-08

### Added
- Technical specification in `docs/spec.md` covering Python API, CLI, CSR Rust core, and boundary invariants.

### Changed
- Updated `pyproject.toml` metadata, `README.md` architecture reference and maintainer section, and synchronized `1.1.1` across Python and Rust manifests.

## [1.1.0] - 2026-11-03 (CalVer: 2026.11.03.1)

### Changed
- Complete OOP engine refactoring with typed dataclasses (`SymbolLocation`, `SymbolUsage`, `ImpactResult`).
- Added concise `impact()` method alongside backward-compatible `blast_radius()`.
- Optimized relative path resolution and symlink boundary recursion protection.
- Passed full test suite and stress tests under 1,000 functions in <0.4s.

## [1.0.0] - 2026-11-02 (CalVer: 2026.11.02.1)

### Added
- Initial public open-source release of `code-graph` (AST Blast Radius & Dependency Impact Analyzer).
- Pure Python AST blast-radius analyzer calculating affected files in <10ms.
- Direct caller and usage extraction across multi-module codebases.
- Answers 'What breaks across the repo if I modify function X?' before editing.
- Full PEP 517/621 packaging and native Kilo Code integration.
- Full PEP 517/621 packaging (`pyproject.toml`, `setup.py`, `MANIFEST.in`, `src/*/py.typed`).
- Native Kilo Code / Kilo integration (`.kilo/kilo.jsonc`, `.kilo/rules/`, `.kilocoderules`).
- Developer tooling: Ruff linter, Mypy strict typing, pre-commit hooks, GitHub Actions CI matrix (Python 3.10–3.13).
- Comprehensive stress benchmarks under extreme concurrency (`tests/test_stress.py`).
- One-line deployment script (`install.sh`).
- Permissive MIT License.

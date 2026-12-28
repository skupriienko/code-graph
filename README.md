# code-graph

[![Version](https://img.shields.io/badge/version-1.1.1-blue.svg)](https://github.com/skupriienko/code-graph/releases/tag/v1.1.1)
[![CI](https://github.com/skupriienko/code-graph/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/code-graph/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**`code-graph`** is a deterministic, zero-runtime-dependency Python 3.10+ package with reader-first documentation, strict verification contracts, and Pure Safe Rust (`#![forbid(unsafe_code)]`) acceleration where applicable.

## The Problem

Editing a shared Python function or method without knowing its callers causes silent regressions across modules. `code-graph` builds a lexical-scope AST dependency graph with symlink boundary protection and an optional pure-safe Rust CSR scanner, returning deterministic blast-radius reports in milliseconds.

## Installation

```bash
pip install -e . --no-build-isolation --no-deps
```

Optional Rust acceleration (`code-graph-rs` binary):

```bash
cargo build --release --manifest-path rust/Cargo.toml
```

## Quickstart

```python
from code_graph import CodeGraph, ImpactResult

graph = CodeGraph("./src").build()
report: ImpactResult = graph.impact("handle_request")
print(report.affected_files_count, report.direct_callers)
```

CLI and runnable examples:

```bash
code-graph impact handle_request --root ./src --json
code-graph summary --root ./src
python examples/01_quickstart.py
python examples/02_real_world_pipeline.py
python examples/03_edge_cases_and_benchmark.py
```

## CLI & API Reference

| Interface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| `CodeGraph(root_dir)` | `.build() -> CodeGraph` | Index `.py` files under `root_dir` |
| `CodeGraph.impact` | `(symbol: str) -> ImpactResult` | Definitions, usages, affected files, direct callers |
| `CodeGraph.blast_radius` | `(symbol: str) -> dict[str, Any]` | JSON-serializable impact dictionary |
| `CodeGraph.file_summary` | `() -> dict[str, Any]` | Aggregate parsed file and symbol counts |
| `code-graph impact` | `<symbol> [--root DIR] [--json]` | CLI blast-radius query |
| `code-graph summary` | `[--root DIR]` | CLI repository metrics |

## Technical Architecture & Specialist Reference

- **Spec & Architecture:** See [docs/spec.md](docs/spec.md) and [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md).
- **Lexical Scope Stack:** Uses recursive `ast.NodeVisitor` with an explicit `func_stack` instead of `ast.walk()` BFS order so calls inside nested or sequential functions map to their true enclosing scope.
- **Boundary & Inode Defense:** Verifies `relative_to(root_dir)` on resolved paths and tracks `st_ino` to block escaping or cyclic symlinks.
- **Rust Core (`code-graph-rs`):** `#![forbid(unsafe_code)]`, zero external crates, indentation-stack Python scanner, and Compressed Sparse Row (`CsrGraph`) index with 1:1 pure-Python fallback.

## Competitive Comparison Matrix

| Capability | `code-graph` | Tree-sitter | Sourcegraph / SCIP | Joern (CPG) | CodeQL | Semgrep |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Primary job | Python blast-radius & callers | Incremental CST parsing | Multi-lang symbol index | Security CPG queries | Taint & vulnerability DB | AST pattern linting |
| Symlink / inode boundary guard | Built-in (`st_ino` + `relative_to`) | N/A | Indexer-dependent | N/A | N/A | Ignore rules |
| Runtime dependencies | `0` (pure stdlib) | C/Rust bindings | Docker / Protobuf | JVM + Scala | Closed CLI + DB | OCaml/Python binary |
| Compressed Sparse Row (CSR) Rust | Optional (`code-graph-rs`) | Native C | Go/Rust indexers | No | No | No |
| Lexical-scope `func_stack` | Built-in (`graph.py`) | Manual query | Compiler-accurate | Full CFG/PDG | Full relational | Pattern-level |
| Multi-language support | Python only (`.py`) | 40+ languages | 10+ languages | Many | 10+ languages | 30+ languages |

See [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full comparison against Tree-sitter, Sourcegraph/SCIP, Joern, CodeQL, Semgrep, and Aider Repo Map.

## When NOT to Use

- **Dynamic metaprogramming or `eval`/`getattr` dispatch:** Static AST and indentation-stack scanning cannot resolve runtime-computed symbol names.
- **Cross-language repositories:** Only Python (`.py`) sources are indexed; use language-specific LSPs for TypeScript, Go, or Rust call graphs.
- **Full type-resolved call graphs:** `code-graph` matches symbol and attribute names lexically without type inference; use `mypy` or a type-aware IDE if overloaded method names collide across unrelated classes.

## Documentation & Examples

- [Technical Specification](docs/spec.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Architecture & Rationale](docs/ARCHITECTURE_AND_RATIONALE.md)
- [Competitive Research](docs/COMPETITIVE_RESEARCH.md)
- [Usage & Examples](docs/USAGE_AND_EXAMPLES.md)
- [Runnable Examples](examples/README.md)

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)

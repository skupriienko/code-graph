# code-graph

[![CI](https://github.com/skupriienko/code-graph/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/code-graph/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Before editing a shared Python function or method, you need to know every file and caller it touches. `code-graph` builds a lexical-scope AST dependency graph with symlink boundary protection and an optional pure-safe Rust scanner, returning deterministic blast-radius reports in milliseconds.

---

## Installation

```bash
pip install -e .
```

Optional Rust acceleration (`code-graph-rs` binary):

```bash
cargo build --release --manifest-path rust/Cargo.toml
```

---

## Quickstart

```python
from code_graph import CodeGraph, ImpactResult

graph = CodeGraph("./src").build()
report: ImpactResult = graph.impact("handle_request")
print(report.affected_files_count, report.direct_callers)
```

CLI:

```bash
code-graph impact handle_request --root ./src --json
code-graph summary --root ./src
```

---

## CLI & API Reference

| Interface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| `CodeGraph(root_dir)` | `.build() -> CodeGraph` | Index `.py` files under `root_dir` |
| `CodeGraph.impact` | `(symbol: str) -> ImpactResult` | Definitions, usages, affected files, direct callers |
| `CodeGraph.blast_radius` | `(symbol: str) -> dict[str, Any]` | JSON-serializable impact dictionary |
| `CodeGraph.file_summary` | `() -> dict[str, Any]` | Aggregate parsed file and symbol counts |
| `code-graph impact` | `<symbol> [--root DIR] [--json]` | CLI blast-radius query |
| `code-graph summary` | `[--root DIR]` | CLI repository metrics |

---

## When NOT to Use

- **Dynamic metaprogramming or `eval`/`getattr` dispatch:** Static AST and indentation-stack scanning cannot resolve runtime-computed symbol names.
- **Cross-language repositories:** Only Python (`.py`) sources are indexed; use language-specific LSPs for TypeScript, Go, or Rust call graphs.
- **Full type-resolved call graphs:** `code-graph` matches symbol and attribute names lexically without type inference; use `mypy` or a type-aware IDE if overloaded method names collide across unrelated classes.

---

## Documentation & Examples

- [Architecture & Rationale](docs/ARCHITECTURE_AND_RATIONALE.md)
- [Usage & Examples](docs/USAGE_AND_EXAMPLES.md)
- [Runnable Examples](examples/README.md)

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)

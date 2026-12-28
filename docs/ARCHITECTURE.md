# code-graph — Architecture

## 1. Architectural Overview

`code-graph` (`v1.1.2`) is a zero-runtime-dependency Python 3.10+ blast-radius and direct-caller impact analyzer for Python codebases. It builds a lexical-scope Abstract Syntax Tree (AST) dependency graph with strict symlink-boundary and inode-cycle defenses (`src/code_graph/graph.py`), paired with an optional zero-crate Pure Safe Rust (`#![forbid(unsafe_code)]`) indentation-stack scanner and Compressed Sparse Row (`CsrGraph`) index (`code-graph-rs`).

Unlike heavyweight security analysis suites or multi-container code-search platforms, `code-graph` indexes a local `.py` directory in milliseconds with zero external dependencies and returns typed `ImpactResult` objects or JSON blast-radius reports.

## 2. Dual-Plane Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                         CONTROL PLANE (Python 3.10+)                        |
|                                                                             |
|  Target Python Root Directory (--root ./src)                                |
|                                     |                                       |
|                                     v                                       |
|  [graph.py]  Boundary & Inode Defense                                       |
|              - Resolve symlinks & verify relative_to(root_dir)              |
|              - Track st_ino set to reject cyclic symlink loops              |
|                                     |                                       |
|         +---------------------------+---------------------------+           |
|         v                                                       v           |
|  [graph.py]  Recursive ast.NodeVisitor               [rust_core /           |
|  - Explicit func_stack (lexical scope)                code-graph-rs]        |
|  - Avoids ast.walk() BFS scope loss                  Indentation-stack      |
|  - Collects defs, usages, direct callers             Python scanner +       |
|                                                      CsrGraph index         |
|                                                      (#![forbid(unsafe)])   |
|         |                                                       |           |
|         +---------------------------+---------------------------+           |
|                                     v                                       |
|  ImpactResult dataclass: definitions, usages, affected_files_count,         |
|                          direct_callers, blast_radius() dict                |
|                                     |                                       |
|                                     v                                       |
|  [cli.py]  `code-graph impact <symbol> --root DIR --json`                   |
|            `code-graph summary --root DIR`                                  |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/code_graph/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `__init__.py` | Public SDK exports (`CodeGraph`, `ImpactResult`) | Typed (`py.typed`), zero runtime dependencies |
| `graph.py` | `CodeGraph(root_dir)`, `.build()`, `.impact()`, `.blast_radius()`, `.file_summary()` | Lexical `func_stack`, `relative_to(root_dir)`, `st_ino` cycle guard |
| `rust_core/` | Bridge & fallback parity for `code-graph-rs` | Zero `unsafe` crates; Compressed Sparse Row (`CsrGraph`) index |
| `cli.py` | Command-line entrypoint (`code-graph`) | `impact <symbol> [--root DIR] [--json]` and `summary [--root DIR]` |

## 4. Why Lexical `func_stack` Instead of `ast.walk()`

Python's standard `ast.walk()` traverses nodes in breadth-first order, discarding parent-child scope boundaries. That causes calls inside nested or sequential functions to be attributed to the wrong enclosing function. `code-graph` uses a recursive `ast.NodeVisitor` maintaining an explicit `func_stack` so every call edge maps deterministically to its true lexical enclosing scope.

## 5. Boundary & Inode Security Defense

Repositories may contain malicious, broken, or cyclic symlinks pointing outside the target directory. During discovery, `graph.py`:

1. Resolves each candidate path and verifies `resolved.relative_to(root_dir)` so traversal cannot escape the workspace boundary.
2. Tracks visited inode numbers (`st_ino`) to terminate safely on directory symlink cycles without infinite recursion.

## 6. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` (pure Python 3.10+ stdlib).
2. **Strict Type Safety**: `mypy --strict` configured across `src/code_graph`.
3. **1:1 Rust/Python Parity**: Optional `code-graph-rs` uses zero external crates and `#![forbid(unsafe_code)]`, with exact pure-Python fallback.
4. **Mutation-Tested Graph Core**: `pyproject.toml` configures `mutmut` across `src/code_graph/`.
5. **Deterministic Reports**: `impact()` and `blast_radius()` emit reproducible, sorted JSON-serializable results.

## 7. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Escaping symlink outside `--root` | Arbitrary host `.py` files indexed | 8 | 2 | 1 | 16 | `resolved.relative_to(root_dir)` boundary check in `graph.py` |
| F2 | Cyclic directory symlink | Infinite traversal / stack overflow | 7 | 2 | 1 | 14 | `st_ino` visited-inode cycle guard |
| F3 | `ast.walk()` BFS scope confusion | Wrong `direct_callers` attribution | 7 | 3 | 1 | 21 | Recursive `ast.NodeVisitor` with explicit `func_stack` |
| F4 | Dynamic `eval`/`getattr` dispatch | Missed runtime-computed caller edge | 5 | 4 | 3 | 60 | Documented explicitly under `When NOT to Use` |
| F5 | Overloaded method name collision | Extra lexical matches across classes | 4 | 3 | 2 | 24 | Documented lexical-matching scope; recommend `mypy`/LSP for types |
| F6 | `code-graph-rs` binary absent | Native CSR acceleration unavailable | 3 | 4 | 1 | 12 | Automatic pure-Python AST fallback |

## 8. Verification & Quality Gates

- **Rust Build (Optional)**: `cargo build --release --manifest-path rust/Cargo.toml`
- **Python Test Suite**: `pytest -W error` (with Hypothesis property tests and `pytest-cov`)
- **Lint & Strict Typing**: `ruff check` and `mypy --strict`
- **Runnable Examples**: `examples/01_quickstart.py`, `examples/02_real_world_pipeline.py`, `examples/03_edge_cases_and_benchmark.py`
- **Related Specifications**: `docs/spec.md`, `docs/ARCHITECTURE_AND_RATIONALE.md`, `docs/USAGE_AND_EXAMPLES.md`, `docs/COMPETITIVE_RESEARCH.md`

## 9. Scope Boundaries

`code-graph` is intentionally scoped to **lexical Python (`.py`) blast-radius and direct-caller analysis**. It does not attempt to replace full-compiler type-resolved call graphs, multi-language SCIP indexers, or deep taint-tracking security engines.

## 10. Example Output Contract (`ImpactResult`)

When querying `graph.impact("handle_request")` or `code-graph impact handle_request --root ./src --json`, the returned structure stays deterministic and JSON-serializable:

- **`symbol`**: Queried function, method, or class identifier.
- **`definitions`**: File paths and line numbers where the symbol is defined.
- **`usages`**: Lexical reference sites collected via recursive `ast.NodeVisitor`.
- **`direct_callers`**: Enclosing function/method names resolved via `func_stack`.
- **`affected_files_count`**: Distinct `.py` files impacted by changing the symbol.

## 11. Operational Notes & CI Integration

- **Pre-Refactor Guard**: Run `code-graph impact <symbol> --root ./src --json` before renaming shared helpers or changing function signatures.
- **Repository Metrics**: Run `code-graph summary --root ./src` to track total indexed `.py` files and symbol counts in CI.
- **Optional Native Build**: Compile `rust/Cargo.toml` with `cargo build --release` when indexing larger Python monorepos; the pure-Python path remains zero-setup and bit-compatible.
- **Zero Side Effects**: All indexing and query commands are strictly read-only against `--root`.

## 12. Performance & Footprint Characteristics

- Pure-Python path requires **0** third-party packages and runs directly on Python 3.10+ stdlib (`ast`, `pathlib`, `json`, `dataclasses`).
- Optional `code-graph-rs` binary uses **0** external Rust crates and `#![forbid(unsafe_code)]`, storing edges in a cache-friendly Compressed Sparse Row (`CsrGraph`) layout.

*Verified for `code-graph` `v1.1.2` (`MIT`).*

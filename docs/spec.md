# code-graph Technical Specification

## 1. Purpose and Scope
`code-graph` indexes Python (`.py`) repositories to answer "what breaks if I edit symbol X?" before changes are made. It computes symbol definitions, call/attribute usages, affected file counts, and direct callers using a lexical-scope AST visitor and an optional pure-safe Rust CSR scanner.

## 2. Public Interfaces

### Python API (`code_graph`)
- `CodeGraph(root_dir: str | Path)`: Initializes a graph rooted at `root_dir`.
- `CodeGraph.build() -> CodeGraph`: Discovers `.py` files within `root_dir`, enforces symlink boundary containment (`relative_to(root_dir)`) and inode cycle detection (`st_ino`), and builds the symbol/caller index.
- `CodeGraph.impact(symbol: str) -> ImpactResult`: Returns definitions (`list[SymbolLocation]`), usages (`list[SymbolUsage]`), `affected_files_count`, `affected_files`, and `direct_callers`.
- `CodeGraph.blast_radius(symbol: str) -> dict[str, Any]`: Returns JSON-serializable impact data.
- `CodeGraph.file_summary() -> dict[str, Any]`: Returns aggregate parsed file and symbol counts.
- Types: `SymbolKind`, `SymbolLocation`, `SymbolUsage`, `ImpactResult`.

### CLI (`code-graph`)
- `code-graph impact <symbol> [--root DIR] [--json]`: Prints blast-radius report for `<symbol>`.
- `code-graph summary [--root DIR]`: Prints repository file and symbol metrics.

## 3. Rust Core & Fallback (`code-graph-rs`)
- `rust/src/lib.rs` enforces `#![forbid(unsafe_code)]` with zero external crates.
- Implements an indentation-stack Python scanner (skipping string literals and `#` comments) and a Compressed Sparse Row (`CsrGraph`) index for $O(1)$ symbol lookup and $O(\text{degree})$ blast-radius aggregation.
- Communicates over a persistent `--worker` pipe (`<byte_len>\n<payload>`), with a 1:1 pure-Python fallback in `code_graph.rust_core.fallback`.

## 4. Invariants
- Symlinks escaping `root_dir` or forming directory cycles are never followed.
- Lexical scope tracking uses an explicit `func_stack` rather than `ast.walk()` BFS order.
- Zero `unsafe` code in Rust sources.

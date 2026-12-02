# Architecture & Rationale

## 1. Lexical Scope Stack vs. BFS AST Walk

`ast.walk()` traverses nodes in breadth-first order, which visits sibling top-level `def` statements before entering their bodies. Tracking `current_func` as a scalar during `ast.walk()` therefore attributes every call in a file to the last function defined. `code-graph` uses a recursive `ast.NodeVisitor` (`_GraphVisitor`) with an explicit `func_stack: list[str]` pushed on `FunctionDef`/`AsyncFunctionDef` entry and popped in `finally`, plus `visit_Attribute` to capture `obj.method()` calls.

## 2. Boundary & Inode Defense

`CodeGraph.build()` resolves each discovered `.py` path and verifies `relative_to(self.root_dir)` before reading, preventing directory-escape symlinks from leaving the repository root. Visited inode numbers (`st_ino`) are tracked to break cyclic symlinks.

## 3. Pure Safe Rust Core (`code-graph-rs`)

`rust/src/lib.rs` enforces `#![forbid(unsafe_code)]` with zero external crates. It provides:
- An indentation-stack Python scanner that skips string literals and `#` comments.
- A Compressed Sparse Row (`CsrGraph`) index for $O(1)$ symbol lookup and $O(\text{degree})$ blast-radius aggregation.
- A persistent `--worker` subprocess speaking length-prefixed UTF-8 frames (`<byte_len>\n<payload>`), with a 1:1 pure-Python fallback in `code_graph.rust_core.fallback`.

# code-graph — Competitive Research

## Executive Summary

Code intelligence and structural analysis tools fall into four distinct categories: **incremental multi-language parsers** (**Tree-sitter**), **precise cross-file indexers & code search** (**Sourcegraph / SCIP / Zoekt**), **agent context-mapping utilities** (**Aider Repo Map**), and **deep static analysis / security engines** (**Joern**, **CodeQL**, **Semgrep**).

`code-graph` (`v1.1.2`) occupies the lightweight, zero-dependency Python niche: fast, deterministic lexical-scope AST blast-radius and direct-caller impact queries with symlink boundary protection and an optional Pure Safe Rust `CsrGraph` scanner—requiring no JVM, no Docker, no database server, and no third-party Python packages.

## Key Research Findings

1. **Repository-Level Code Graphs Outperform Flat Vector RAG**: *RepoGraph* (ICLR 2025) demonstrated that maintaining repository-level structural code graphs substantially improves AI software engineering performance on SWE-bench and CrossCodeEval compared to flat chunk retrieval (https://arxiv.org/abs/2410.14684).
2. **Graph-Integrated Models & Agentless Graph RAG Cut Token Waste**: Recent 2025 work such as *Code Graph Model (CGM)* shows that feeding structural graph context deterministically reduces iterative `grep` exploration and boosts open-weight models on SWE-bench Lite (https://arxiv.org/abs/2505.16901).
3. **SCIP Superseded LSIF for Compiler-Accurate Code Intelligence**: Sourcegraph introduced **SCIP** (Protocol Buffers) to replace the verbose JSON-based **LSIF** format, enabling exact cross-file definition/reference lookup via unique symbol IDs (https://github.com/sourcegraph/scip).
4. **Tree-sitter Enables Incremental Multi-Language Parsing**: Built by GitHub, **Tree-sitter** constructs concrete syntax trees across 40+ languages without requiring a full compiler environment, serving as the parsing foundation for **Aider** and most modern code-graph tools (https://tree-sitter.github.io/tree-sitter/).
5. **Code Property Graphs (CPGs) Dominate Deep Security Auditing**: **Joern** unifies ASTs, control flow graphs (CFGs), and program dependence graphs (PDGs) for taint tracking and vulnerability research, though with much higher JVM/Scala operational overhead than a lightweight blast-radius tool (https://joern.io/).
6. **Filesystem Boundary Safety Matters for Agentic Indexing**: Automated indexing tools invoked by AI agents inside arbitrary workspaces must guard against escaping and cyclic symlinks—a core design invariant enforced in `code-graph` via `relative_to(root_dir)` and `st_ino` tracking.

## Competitor Profiles

### 1. Tree-sitter
- **Category**: Incremental multi-language concrete syntax tree parser (https://tree-sitter.github.io/tree-sitter/).
- **Strengths**: Supports 40+ languages, fault-tolerant incremental parsing for editors, fast native C/Rust core.
- **Limitations**: Low-level parsing library—it does not ship a ready-made Python blast-radius CLI, symlink boundary guard, or `ImpactResult` caller report out of the box.

### 2. Sourcegraph / SCIP / Zoekt
- **Category**: Enterprise code search & precise code intelligence protocol (https://github.com/sourcegraph/scip).
- **Strengths**: Exact compiler-backed symbol resolution (`scip-python`, `scip-typescript`, etc.), blazing-fast regex search via **Zoekt**, scales to massive multi-repo organizations.
- **Limitations**: Heavy operational footprint (Protobuf indexers, optional search services) compared to running `code-graph impact` on a local directory with zero setup.

### 3. Aider Repo Map
- **Category**: Integrated terminal-agent repository map generator (https://aider.chat/docs/repomap.html).
- **Strengths**: Zero-config PageRank-ranked signature map injected directly into LLM prompts using Tree-sitter.
- **Limitations**: Designed as an internal prompt-packing component for Aider rather than a standalone `ImpactResult` / `blast_radius()` library and CLI.

### 4. Joern
- **Category**: Open-source Code Property Graph (CPG) security analysis platform (https://joern.io/).
- **Strengths**: Combines AST, CFG, and PDG for deep inter-procedural taint analysis and vulnerability discovery across multiple languages.
- **Limitations**: Heavy JVM/Scala footprint and steeper query language learning curve; overkill for fast Python direct-caller impact checks.

### 5. CodeQL (GitHub)
- **Category**: Relational static analysis & security vulnerability engine (https://codeql.github.com/).
- **Strengths**: Treats code as a queryable relational database with industry-leading security query packs for CI/CD.
- **Limitations**: Closed-source CLI, slow database creation on large repos, designed for security scanning rather than sub-second interactive caller lookup.

### 6. Semgrep
- **Category**: Fast structural AST pattern-matching linter (https://semgrep.dev/).
- **Strengths**: Ergonomic rule syntax across 30+ languages, fast CI execution for security and style guardrails.
- **Limitations**: Pattern-matching linter rather than a persistent dependency/caller graph returning transitive `affected_files_count`.

## Multi-Dimensional Comparison Matrix

| Dimension | `code-graph` | Tree-sitter | Sourcegraph / SCIP | Aider Repo Map | Joern (CPG) | CodeQL |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Job** | Python blast-radius & callers | CST parsing lib | Multi-lang symbol index | Prompt context map | Security CPG queries | Security taint DB |
| **Lexical Scope / Callers** | Built-in (`func_stack`) | Manual query | Compiler-exact | PageRank ranking | Full CFG/PDG | Full relational |
| **Symlink / Inode Guard** | Built-in (`st_ino`) | N/A | Indexer-dependent | N/A | N/A | N/A |
| **Runtime Dependencies** | `0` (pure stdlib) | C/Rust libs | Protobuf / Docker | Python + tree-sitter | JVM + Scala | Closed CLI + DB |
| **Native Rust Accelerator** | Optional (`code-graph-rs`) | Native C | Go/Rust indexers | No | No | No |
| **Multi-Language Support** | Python only (`.py`) | 40+ languages | 10+ languages | Many | Many | 10+ languages |
| **Type-Resolved Calls** | No (lexical) | No | Yes (via indexer) | No | Partial | Yes |
| **Taint / Security Queries** | No | No | No | No | Yes (gold std) | Yes (gold std) |
| **Setup Time** | Instant (`pip install -e .`) | Build grammar | Minutes (index) | Built into Aider | Minutes (JVM) | Minutes (DB build) |
| **License** | MIT | MIT | Apache-2.0 | Apache-2.0 | Apache-2.0 | Commercial / Free OSS |

## Architectural Differentiators

- **Zero-Dependency Simplicity**: Runs instantly on Python 3.10+ stdlib alone—no JVM, no Docker, no C compiler required for the pure-Python path.
- **Explicit Scope Precision**: Uses recursive `ast.NodeVisitor` + `func_stack` rather than `ast.walk()` BFS order so caller attribution stays accurate for nested and sequential functions.
- **CSR Rust Acceleration**: Optional `code-graph-rs` uses zero external crates and a Compressed Sparse Row (`CsrGraph`) index for fast queries on larger Python trees.
- **Defense-in-Depth Filesystem Traversal**: Enforces `relative_to(root_dir)` and `st_ino` cycle checks out of the box.

## When Competitors Are Strictly Superior

- Choose **Tree-sitter** when building a **custom multi-language parser or editor plugin** spanning 40+ languages.
- Choose **Sourcegraph / SCIP / Zoekt** when you need **compiler-exact cross-file symbol resolution** and blazing regex search across polyglot monorepos.
- Choose **Aider Repo Map** when you want an **automatic PageRank summary map** injected directly into an interactive coding agent's prompt.
- Choose **Joern** or **CodeQL** when conducting **deep security vulnerability research, inter-procedural taint analysis, or CFG/PDG program slicing**.
- Choose **Semgrep** when enforcing **custom pattern-based lint and security rules** across 30+ languages in CI.

## Evaluation Methodology

Each tool was evaluated on documented upstream capabilities for code indexing, caller/impact analysis, dependency footprint, security analysis, and multi-language reach. No synthetic latency benchmarks against external hosted services are claimed.

## Maintenance & Update Cadence

- **Quarterly**: Re-verify upstream links and capabilities for Tree-sitter, Sourcegraph/SCIP, Aider, Joern, CodeQL, and Semgrep.
- **Per Release**: Re-run `pytest -q --repos code-graph` alongside `pytest -W error`.

## Sources & References

1. *RepoGraph: Enhancing AI Software Engineering with Repository-level Code Graph* (ICLR 2025, arXiv): https://arxiv.org/abs/2410.14684
2. *Code Graph Model (CGM)* (arXiv): https://arxiv.org/abs/2505.16901
3. SCIP Code Intelligence Protocol: https://github.com/sourcegraph/scip
4. Tree-sitter Documentation: https://tree-sitter.github.io/tree-sitter/
5. Aider Repo Map Documentation: https://aider.chat/docs/repomap.html
6. Joern — The Bug Hunter's Workbench (CPG): https://joern.io/
7. GitHub CodeQL: https://codeql.github.com/
8. Semgrep: https://semgrep.dev/

## Deep-Dive Trade-Offs: Lexical AST Graph vs. Heavy Indexers

1. **Setup Friction vs. Type Precision**:
   - **Sourcegraph / SCIP** and **CodeQL** achieve high semantic accuracy by invoking compiler-aware indexers or building full relational databases.
   - That precision costs minutes of setup, external runtimes, and ongoing index maintenance.
   - `code-graph` trades away cross-language and type-inferred resolution to give Python teams an **instant, zero-dependency** caller and blast-radius report in a single command.

2. **Lexical Scope vs. Flat `grep`**:
   - Raw `ripgrep` / `grep` finds string matches across comments, docstrings, and strings, and cannot attribute a call to its enclosing function.
   - `code-graph`'s recursive `ast.NodeVisitor` with an explicit `func_stack` avoids both string noise and `ast.walk()` BFS scope confusion.

3. **Security vs. Everyday Refactoring**:
   - **Joern** (CPG) and **CodeQL** are built for deep vulnerability hunting, taint tracking, and CFG/PDG program slicing.
   - `code-graph` is built for everyday Python refactoring safety and AI coding-agent pre-edit impact checks.

## Summary Recommendation

- Use **`code-graph`** when you need **fast, zero-dependency Python blast-radius and direct-caller reports** inside local dev loops, CI, or coding agents.
- Pair it with **`mypy --strict`** when you need full static type checking across overloaded method names.
- Upgrade to **Sourcegraph / SCIP / Zoekt** for polyglot monorepo search and compiler-exact navigation.
- Use **Joern** or **CodeQL** when performing deep security audits and taint analysis.

## Glossary

- **AST (Abstract Syntax Tree)**: Tree representation of Python syntactic structure produced by `ast.parse`.
- **CPG (Code Property Graph)**: Unified AST + CFG + PDG graph used by Joern for security queries.
- **CSR (Compressed Sparse Row)**: Compact adjacency-array graph layout used by `code-graph-rs`.
- **SCIP**: Sourcegraph's Protocol-Buffers code intelligence protocol superseding LSIF.
- **`st_ino`**: POSIX inode identifier tracked by `code-graph` to prevent cyclic symlink loops.

*Last verified against upstream documentation in 2026.*

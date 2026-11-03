# code-graph

[![CI](https://github.com/skupriienko/code-graph/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/code-graph/actions)
[![Kilo Code Compatible](https://img.shields.io/badge/Kilo%20Code-Compatible-6366f1.svg)](https://kilo.org)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Types: Mypy](https://img.shields.io/badge/types-mypy-blue.svg)](https://mypy-lang.org/)

> **AST Blast Radius & Dependency Impact Analyzer for AI Agents & Developers**  
> Pure Python AST blast-radius analyzer. Answers *"What breaks across the repository if I modify function or class X?"* in <10ms.

---

## 🚀 Key Highlights

- **Pure Python Standard Library:** Zero heavy external runtime dependencies. Instant startup (<10ms).
- **Symlink & Boundary Defense:** Prevents infinite recursive symlink loops and restricts AST indexing strictly within project boundaries.
- **Direct Caller Tracing:** Automatically identifies callers, affected files, line numbers, and symbol definitions.
- **Native AI Tooling Integration:** Official first-class configuration for **Kilo Code**, **Claude Code**, **Cursor**, **Windsurf**, and **GitHub Copilot**.
- **Determinism & Performance:** Analyzes 1,000 functions across 50 files in <0.36s with sub-millisecond query latency.

---

## ⚡ Architecture & Workflow

```mermaid
flowchart TD
    Repo["Codebase Directory (.py)"] --> ASTVisitor["CodeGraph AST Indexer"]
    ASTVisitor --> InodeGate{"Symlink & Boundary Gate"}
    InodeGate --> DefsIndex[("Symbol Definitions Map")]
    InodeGate --> UsagesIndex[("Symbol Usages & Callers Map")]
    
    Target["Target Symbol Query"] --> ImpactEngine["Impact & Blast Radius Calculator"]
    DefsIndex --> ImpactEngine
    UsagesIndex --> ImpactEngine
    
    ImpactEngine --> Report["ImpactReport / JSON Receipt<br/>(Affected Files, Usages, Callers)"]
```

---

## 📦 Installation

```bash
# Clone and install in editable mode
git clone https://github.com/skupriienko/code-graph.git
cd code-graph
bash install.sh
```

Or install via `pip`:
```bash
pip install -e .
```

---

## 🛠️ CLI Usage

```bash
# Calculate blast radius for a symbol
code-graph impact target_critical_func --root ./src

# Output raw JSON for agent pipelines
code-graph impact MyClass --root . --json

# Aggregate metrics across the codebase
code-graph summary --root ./src
```

---

## 🐍 Python API

```python
from code_graph import CodeGraph, ImpactResult

# Index the codebase
graph = CodeGraph("./src").build()

# Query blast radius
report: ImpactResult = graph.impact("handle_request")
print(f"Affected files count: {report.affected_files_count}")
print(f"Direct callers: {report.direct_callers}")
for use in report.usages_sample:
    print(f"  {use.file}:{use.line}")
```

---

## 🤖 AI Tools Compatibility Matrix

| AI Environment | Integration Type | Path / Configuration |
| :--- | :--- | :--- |
| **Kilo / KiloCode** | Native Rules & Tools | `.kilo/kilo.jsonc` & `.kilo/rules/code-graph.md` |
| **Cursor** | Project Rules | `.cursorrules` / `.kilo/rules/` |
| **Claude Code** | CLI & Sub-loops | Direct tool call via `code-graph` |
| **Windsurf** | Agent Rules | `.windsurfrules` |
| **Aider / Copilot** | CLI Utilities | Standard shell execution |

---

## 🧪 Testing & Stress Benchmarks

```bash
# Run pytest stress test suite (1,000 functions across 50 files in <0.4s)
pytest -v tests/test_stress.py
```

---

## 📄 License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)

# Usage & Examples

## Python API

```python
from code_graph import CodeGraph, SymbolKind

graph = CodeGraph("./src").build()
impact = graph.impact("process_event")
for loc in impact.definitions:
    print(loc.file, loc.line, loc.kind)
```

## Direct Rust Worker Usage

```python
from code_graph.rust_core import csr_impact, is_rust_available, scan_python_source

scan = scan_python_source("app.py", "def a():\n    b()\n", use_rust=is_rust_available())
impact = csr_impact("b", scan["references"], use_rust=is_rust_available())
print(impact)
```

## Running the Examples

```bash
PYTHONPATH=src python examples/01_quickstart.py
PYTHONPATH=src python examples/02_real_world_pipeline.py
PYTHONPATH=src python examples/03_edge_cases_and_benchmark.py
```

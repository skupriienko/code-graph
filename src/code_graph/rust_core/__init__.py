"""Pure safe Rust core bridge with 1:1 pure-Python fallback."""

from code_graph.rust_core.fallback import (
    csr_impact_py,
    scan_python_source_py,
)
from code_graph.rust_core.worker import (
    RustWorker,
    csr_impact,
    is_rust_available,
    scan_python_source,
)

__all__ = [
    "RustWorker",
    "csr_impact",
    "csr_impact_py",
    "is_rust_available",
    "scan_python_source",
    "scan_python_source_py",
]

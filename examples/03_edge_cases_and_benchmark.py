"""Edge cases and Rust/Python benchmark comparison."""

from __future__ import annotations

import time

from code_graph.rust_core import is_rust_available, scan_python_source, scan_python_source_py


def main() -> None:
    sample = "\n".join(f"def fn_{i}():\n    return target({i})\n" for i in range(200))
    t0 = time.perf_counter()
    py_res = scan_python_source_py("bench.py", sample)
    t_py = time.perf_counter() - t0

    t1 = time.perf_counter()
    rs_res = scan_python_source("bench.py", sample, use_rust=is_rust_available())
    t_rs = time.perf_counter() - t1

    print(
        f"Rust available: {is_rust_available()} | "
        f"py_defs={len(py_res['definitions'])} ({t_py * 1000:.2f}ms) | "
        f"rs_defs={len(rs_res['definitions'])} ({t_rs * 1000:.2f}ms)"
    )


if __name__ == "__main__":
    main()

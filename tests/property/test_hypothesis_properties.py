"""Property-based tests and Rust<->Python parity checks for code_graph."""

from __future__ import annotations

import tempfile
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule

from code_graph import CodeGraph
from code_graph.rust_core import (
    csr_impact_py,
    is_rust_available,
    scan_python_source,
    scan_python_source_py,
)

IDENT = st.from_regex(r"[a-z][a-z0-9_]{1,10}", fullmatch=True).filter(
    lambda s: s not in {"if", "in", "is", "or", "as", "for", "def", "try", "not", "and", "del"}
)


@given(caller=IDENT, callee=IDENT)
@settings(max_examples=10, deadline=None)
def test_rust_python_parity_on_function_calls(caller: str, callee: str) -> None:
    if caller == callee:
        return
    src = f"def {caller}():\n    return {callee}()\n\ndef {callee}():\n    return 1\n"
    py_res = scan_python_source_py("mod.py", src)
    rs_res = scan_python_source("mod.py", src, use_rust=is_rust_available())

    py_defs = {(d["name"], d["type"]) for d in py_res["definitions"]}
    rs_defs = {(d["name"], d["type"]) for d in rs_res["definitions"]}
    assert py_defs == rs_defs

    py_imp = csr_impact_py(callee, py_res["references"])
    rs_imp = csr_impact_py(callee, rs_res["references"])
    assert py_imp["direct_callers"] == rs_imp["direct_callers"] == [caller]


class CodeGraphStateMachine(RuleBasedStateMachine):
    """Stateful model verifying incremental file additions preserve definitions."""

    def __init__(self) -> None:
        super().__init__()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.expected_funcs: set[str] = set()
        self._counter = 0

    @rule(name=IDENT)
    def add_function_file(self, name: str) -> None:
        fname = f"{name}_{self._counter}"
        self._counter += 1
        (self.root / f"m_{self._counter}.py").write_text(
            f"def {fname}():\n    return 1\n", encoding="utf-8"
        )
        self.expected_funcs.add(fname)
        g = CodeGraph(self.root).build()
        assert self.expected_funcs.issubset(g.definitions.keys())

    def teardown(self) -> None:
        self._tmp.cleanup()


CodeGraphStateMachine.TestCase.settings = settings(
    max_examples=5, stateful_step_count=5, deadline=None
)
TestCodeGraphStateful = CodeGraphStateMachine.TestCase

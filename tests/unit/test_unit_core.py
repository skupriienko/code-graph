"""Unit tests for code_graph core AST visitor and exports."""

from __future__ import annotations

from pathlib import Path

from code_graph import (
    CodeGraph,
    ImpactResult,
    SymbolKind,
    SymbolLocation,
    SymbolUsage,
    __version__,
)


def test_public_exports_and_version() -> None:
    assert __version__ == "1.1.0"
    assert SymbolKind.FUNCTION == "FunctionDef"
    loc = SymbolLocation(file="a.py", line=1, kind="FunctionDef")
    assert loc.to_dict()["type"] == "FunctionDef"
    usage = SymbolUsage(file="a.py", line=2)
    assert usage.to_dict() == {"file": "a.py", "line": 2}


def test_lexical_scope_stack_multi_function_attribution(tmp_path: Path) -> None:
    src = tmp_path / "multi.py"
    src.write_text(
        (
            "def target():\n"
            "    return 1\n\n"
            "def first_caller():\n"
            "    return target()\n\n"
            "def second_unrelated():\n"
            "    return 42\n\n"
            "async def async_caller():\n"
            "    return target()\n"
        ),
        encoding="utf-8",
    )
    graph = CodeGraph(tmp_path).build()
    res: ImpactResult = graph.impact("target")
    assert res.direct_callers == ["async_caller", "first_caller"]
    assert "second_unrelated" not in res.direct_callers
    assert res.total_usages == 2


def test_attribute_call_tracking(tmp_path: Path) -> None:
    src = tmp_path / "svc.py"
    src.write_text(
        (
            "class Service:\n"
            "    def execute_job(self):\n"
            "        return 1\n\n"
            "def handler(svc):\n"
            "    return svc.execute_job()\n"
        ),
        encoding="utf-8",
    )
    graph = CodeGraph(tmp_path).build()
    res = graph.impact("execute_job")
    assert res.direct_callers == ["handler"]
    assert res.affected_files == ["svc.py"]


def test_missing_root_and_summary(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    graph = CodeGraph(missing).build()
    assert graph.parsed_files == 0
    summary = graph.file_summary()
    assert summary["total_files_parsed"] == 0
    assert summary["total_defined_symbols"] == 0

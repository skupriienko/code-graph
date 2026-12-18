"""Integration tests for code-graph CLI and Rust worker pipeline."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from code_graph.rust_core import csr_impact, is_rust_available, scan_python_source


def test_cli_impact_and_summary(tmp_path: Path) -> None:
    (tmp_path / "core.py").write_text("def alpha():\n    return 1\n", encoding="utf-8")
    (tmp_path / "app.py").write_text(
        "from core import alpha\ndef run():\n    return alpha()\n", encoding="utf-8"
    )

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "code_graph.cli",
            "impact",
            "alpha",
            "--root",
            str(tmp_path),
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["symbol"] == "alpha"
    assert data["direct_callers"] == ["run"]
    assert data["affected_files_count"] == 1

    proc_sum = subprocess.run(
        [sys.executable, "-m", "code_graph.cli", "summary", "--root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    summary = json.loads(proc_sum.stdout)
    assert summary["total_files_parsed"] == 2


def test_rust_worker_integration() -> None:
    src = "def alpha():\n    beta()\n\ndef beta():\n    pass\n"
    res = scan_python_source("sample.py", src, use_rust=is_rust_available())
    assert res["ok"] is True
    assert any(d["name"] == "alpha" for d in res["definitions"])
    imp = csr_impact("beta", res["references"], use_rust=is_rust_available())
    assert imp["total_usages"] == 1
    assert imp["direct_callers"] == ["alpha"]

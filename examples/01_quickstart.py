"""Quickstart example for code_graph."""

from __future__ import annotations

import tempfile
from pathlib import Path

from code_graph import CodeGraph


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "core.py").write_text("def compute(x):\n    return x * 2\n", encoding="utf-8")
        (root / "api.py").write_text(
            "from core import compute\ndef handle():\n    return compute(21)\n", encoding="utf-8"
        )
        graph = CodeGraph(root).build()
        res = graph.impact("compute")
        print(
            f"Symbol: {res.symbol}, affected files: {res.affected_files}, callers: {res.direct_callers}"
        )


if __name__ == "__main__":
    main()

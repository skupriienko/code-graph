"""Real-world multi-file refactoring impact pipeline example."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from code_graph import CodeGraph


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "db.py").write_text(
            "class Repo:\n    def fetch_user(self, uid):\n        return {'id': uid}\n",
            encoding="utf-8",
        )
        (root / "service.py").write_text(
            "def load_profile(repo, uid):\n    return repo.fetch_user(uid)\n",
            encoding="utf-8",
        )
        (root / "views.py").write_text(
            "from service import load_profile\ndef profile_view(repo):\n    return load_profile(repo, 1)\n",
            encoding="utf-8",
        )
        graph = CodeGraph(root).build()
        report = graph.blast_radius("fetch_user")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

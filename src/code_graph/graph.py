"""code_graph — AST Blast Radius & Dependency Impact Analyzer."""

from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path
from typing import Any


class CodeGraph:
    """Builds an AST symbol dependency graph across a codebase with symlink & boundary protection."""

    def __init__(self, root_dir: Path | str = ".") -> None:
        self.root_dir = Path(root_dir).resolve()
        self.definitions: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.usages: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.imports: dict[str, set[str]] = defaultdict(set)
        self.callers: dict[str, set[str]] = defaultdict(set)

    def build(self) -> CodeGraph:
        """Parses all Python files under root_dir with boundary & recursion protection."""
        if not self.root_dir.is_dir():
            return self

        visited_inodes: set[int] = set()

        for py_file in self.root_dir.rglob("*.py"):
            # Skip hidden, virtualenvs, cache, and dist directories
            parts = py_file.parts
            if any(
                p.startswith(".")
                or p in ("venv", "env", "node_modules", "build", "dist", "__pycache__")
                for p in parts
            ):
                continue

            # Prevent infinite symlink recursion
            try:
                stat = py_file.stat()
                if stat.st_ino in visited_inodes:
                    continue
                visited_inodes.add(stat.st_ino)
            except OSError:
                continue

            # Check boundary
            try:
                rel_path = str(py_file.resolve().relative_to(self.root_dir))
            except ValueError:
                # File points outside root_dir via symlink; skip for boundary safety
                continue

            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(content, filename=str(py_file))

                current_func: str | None = None

                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        self.definitions[node.name].append(
                            {
                                "file": rel_path,
                                "line": node.lineno,
                                "type": type(node).__name__,
                            }
                        )
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            current_func = node.name
                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            self.imports[rel_path].add(alias.name)
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            self.imports[rel_path].add(node.module)
                    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                        self.usages[node.id].append(
                            {
                                "file": rel_path,
                                "line": node.lineno,
                            }
                        )
                        if current_func and node.id != current_func:
                            self.callers[node.id].add(current_func)
            except (SyntaxError, ValueError, OSError):
                continue
        return self

    def blast_radius(self, symbol: str) -> dict[str, Any]:
        """Calculates definition sites and all affected files/usages for a symbol."""
        defs = self.definitions.get(symbol, [])
        uses = self.usages.get(symbol, [])
        affected_files = sorted({u["file"] for u in uses})
        callers = sorted(self.callers.get(symbol, set()))

        return {
            "symbol": symbol,
            "definitions": defs,
            "total_usages": len(uses),
            "affected_files_count": len(affected_files),
            "affected_files": affected_files,
            "direct_callers": callers,
            "usages_sample": uses[:20],
        }

    def file_summary(self) -> dict[str, Any]:
        """Returns aggregate metrics of indexed symbols and files."""
        return {
            "root": str(self.root_dir),
            "total_defined_symbols": len(self.definitions),
            "total_usages_indexed": sum(len(v) for v in self.usages.values()),
            "total_files_with_imports": len(self.imports),
        }

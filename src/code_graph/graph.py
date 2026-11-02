"""code_graph — AST Blast Radius & Dependency Impact Analyzer."""
from __future__ import annotations

import ast
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set

class CodeGraph:
    """Builds an AST symbol dependency graph across a codebase."""

    def __init__(self, root_dir: Path | str = ".") -> None:
        self.root_dir = Path(root_dir).resolve()
        self.definitions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.usages: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.imports: Dict[str, Set[str]] = defaultdict(set)
        self.callers: Dict[str, Set[str]] = defaultdict(set)

    def build(self) -> "CodeGraph":
        """Parses all Python files under root_dir."""
        for py_file in self.root_dir.rglob("*.py"):
            parts = py_file.parts
            if any(
                p.startswith(".")
                or p in ("venv", "env", "node_modules", "build", "dist", "__pycache__")
                for p in parts
            ):
                continue

            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(content, filename=str(py_file))
                rel_path = str(py_file.relative_to(self.root_dir))

                current_func: str | None = None

                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        self.definitions[node.name].append({
                            "file": rel_path,
                            "line": node.lineno,
                            "type": type(node).__name__,
                        })
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            current_func = node.name
                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            self.imports[rel_path].add(alias.name)
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            self.imports[rel_path].add(node.module)
                    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                        self.usages[node.id].append({
                            "file": rel_path,
                            "line": node.lineno,
                        })
                        if current_func and node.id != current_func:
                            self.callers[node.id].add(current_func)
            except Exception:
                continue
        return self

    def blast_radius(self, symbol: str) -> Dict[str, Any]:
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

    def file_summary(self) -> Dict[str, Any]:
        """Returns aggregate metrics of indexed symbols and files."""
        return {
            "root": str(self.root_dir),
            "total_defined_symbols": len(self.definitions),
            "total_usages_indexed": sum(len(v) for v in self.usages.values()),
            "total_files_with_imports": len(self.imports),
        }

"""1:1 pure-Python fallback for code_graph.rust_core."""

from __future__ import annotations

import ast
from typing import Any


def scan_python_source_py(rel_path: str, source: str) -> dict[str, Any]:
    """Scan Python source using stdlib AST with lexical scope stack."""
    definitions: list[dict[str, Any]] = []
    references: list[dict[str, Any]] = []
    imports_set: set[str] = set()
    func_stack: list[str] = []

    class _Visitor(ast.NodeVisitor):
        def _record(self, name: str, lineno: int) -> None:
            caller = func_stack[-1] if func_stack and func_stack[-1] != name else None
            references.append(
                {"name": name, "file": rel_path, "line": lineno, "caller": caller}
            )

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            definitions.append(
                {
                    "name": node.name,
                    "file": rel_path,
                    "line": node.lineno,
                    "type": "FunctionDef",
                }
            )
            func_stack.append(node.name)
            try:
                self.generic_visit(node)
            finally:
                func_stack.pop()

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            definitions.append(
                {
                    "name": node.name,
                    "file": rel_path,
                    "line": node.lineno,
                    "type": "AsyncFunctionDef",
                }
            )
            func_stack.append(node.name)
            try:
                self.generic_visit(node)
            finally:
                func_stack.pop()

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            definitions.append(
                {
                    "name": node.name,
                    "file": rel_path,
                    "line": node.lineno,
                    "type": "ClassDef",
                }
            )
            self.generic_visit(node)

        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                imports_set.add(alias.name)
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            if node.module:
                imports_set.add(node.module)
            self.generic_visit(node)

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Load):
                self._record(node.id, node.lineno)
            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute) -> None:
            if isinstance(node.ctx, ast.Load):
                self._record(node.attr, node.lineno)
            self.generic_visit(node)

    try:
        tree = ast.parse(source, filename=rel_path)
        _Visitor().visit(tree)
    except SyntaxError:
        pass

    return {
        "ok": True,
        "definitions": definitions,
        "references": references,
        "imports": sorted(imports_set),
    }


def csr_impact_py(symbol: str, references: list[dict[str, Any]]) -> dict[str, Any]:
    """Pure-Python CSR-equivalent impact aggregation."""
    matching = [r for r in references if r.get("name") == symbol]
    affected_files = sorted({str(r["file"]) for r in matching})
    direct_callers = sorted({str(r["caller"]) for r in matching if r.get("caller")})
    return {
        "ok": True,
        "total_usages": len(matching),
        "affected_files": affected_files,
        "direct_callers": direct_callers,
    }

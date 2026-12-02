"""code_graph — AST Blast Radius & Dependency Impact Analyzer."""

from __future__ import annotations

import ast
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class SymbolKind(str, Enum):
    """Classification of code symbols."""

    FUNCTION = "FunctionDef"
    ASYNC_FUNCTION = "AsyncFunctionDef"
    CLASS = "ClassDef"
    IMPORT = "Import"


@dataclass(frozen=True)
class SymbolLocation:
    """Location and metadata of a symbol definition."""

    file: str
    line: int
    kind: str

    def to_dict(self) -> dict[str, Any]:
        return {"file": self.file, "line": self.line, "type": self.kind}


@dataclass(frozen=True)
class SymbolUsage:
    """Location where a symbol is referenced."""

    file: str
    line: int

    def to_dict(self) -> dict[str, Any]:
        return {"file": self.file, "line": self.line}


@dataclass(frozen=True)
class ImpactResult:
    """Blast radius impact analysis outcome."""

    symbol: str
    definitions: list[SymbolLocation]
    total_usages: int
    affected_files_count: int
    affected_files: list[str]
    usages_sample: list[SymbolUsage]
    direct_callers: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "definitions": [d.to_dict() for d in self.definitions],
            "total_usages": self.total_usages,
            "affected_files_count": self.affected_files_count,
            "affected_files": self.affected_files,
            "usages_sample": [u.to_dict() for u in self.usages_sample],
            "direct_callers": self.direct_callers,
        }


class _GraphVisitor(ast.NodeVisitor):
    """Recursive AST visitor maintaining a lexical function scope stack."""

    def __init__(
        self,
        rel_path: str,
        definitions: dict[str, list[SymbolLocation]],
        usages: dict[str, list[SymbolUsage]],
        imports: dict[str, set[str]],
        callers: dict[str, set[str]],
    ) -> None:
        self.rel_path = rel_path
        self.definitions = definitions
        self.usages = usages
        self.imports = imports
        self.callers = callers
        self.func_stack: list[str] = []

    def _record_usage(self, name: str, lineno: int) -> None:
        self.usages[name].append(SymbolUsage(file=self.rel_path, line=lineno))
        if self.func_stack:
            enclosing = self.func_stack[-1]
            if name != enclosing:
                self.callers[name].add(enclosing)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.definitions[node.name].append(
            SymbolLocation(
                file=self.rel_path,
                line=node.lineno,
                kind=SymbolKind.FUNCTION.value,
            )
        )
        self.func_stack.append(node.name)
        try:
            self.generic_visit(node)
        finally:
            self.func_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.definitions[node.name].append(
            SymbolLocation(
                file=self.rel_path,
                line=node.lineno,
                kind=SymbolKind.ASYNC_FUNCTION.value,
            )
        )
        self.func_stack.append(node.name)
        try:
            self.generic_visit(node)
        finally:
            self.func_stack.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.definitions[node.name].append(
            SymbolLocation(
                file=self.rel_path,
                line=node.lineno,
                kind=SymbolKind.CLASS.value,
            )
        )
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.imports[self.rel_path].add(alias.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            self.imports[self.rel_path].add(node.module)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self._record_usage(node.id, node.lineno)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.ctx, ast.Load):
            self._record_usage(node.attr, node.lineno)
        self.generic_visit(node)


class CodeGraph:
    """Builds an AST symbol dependency graph across a codebase with symlink & boundary protection."""

    IGNORE_DIRS = frozenset(
        {
            ".git",
            ".venv",
            "venv",
            "env",
            "node_modules",
            "build",
            "dist",
            "__pycache__",
            "archive",
            "backups",
            "www",
        }
    )

    def __init__(self, root_dir: Path | str = ".") -> None:
        self.root_dir = Path(root_dir).resolve()
        self.definitions: dict[str, list[SymbolLocation]] = defaultdict(list)
        self.usages: dict[str, list[SymbolUsage]] = defaultdict(list)
        self.imports: dict[str, set[str]] = defaultdict(set)
        self.callers: dict[str, set[str]] = defaultdict(set)
        self.parsed_files: int = 0

    def build(self) -> CodeGraph:
        """Parses all Python files under root_dir with boundary & recursion protection."""
        if not self.root_dir.is_dir():
            return self

        visited_inodes: set[int] = set()

        for py_file in sorted(self.root_dir.rglob("*.py")):
            try:
                rel = py_file.resolve().relative_to(self.root_dir)
            except ValueError:
                continue

            rel_parts = rel.parts
            if any(p.startswith(".") or p in self.IGNORE_DIRS for p in rel_parts[:-1]):
                continue

            try:
                stat = py_file.stat()
                if stat.st_ino in visited_inodes:
                    continue
                visited_inodes.add(stat.st_ino)
            except OSError:
                continue

            rel_path = str(rel)

            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(content, filename=str(py_file))
                self.parsed_files += 1
                visitor = _GraphVisitor(
                    rel_path=rel_path,
                    definitions=self.definitions,
                    usages=self.usages,
                    imports=self.imports,
                    callers=self.callers,
                )
                visitor.visit(tree)
            except (SyntaxError, ValueError, OSError):
                continue
        return self

    def impact(self, symbol: str) -> ImpactResult:
        """Calculates definition sites and all affected files/usages for a symbol."""
        defs = self.definitions.get(symbol, [])
        uses = self.usages.get(symbol, [])
        affected_files = sorted({u.file for u in uses})
        callers = sorted(self.callers.get(symbol, set()))

        return ImpactResult(
            symbol=symbol,
            definitions=defs,
            total_usages=len(uses),
            affected_files_count=len(affected_files),
            affected_files=affected_files,
            usages_sample=uses[:15],
            direct_callers=callers,
        )

    def blast_radius(self, symbol: str) -> dict[str, Any]:
        """Backward-compatible dictionary blast radius output."""
        return self.impact(symbol).to_dict()

    def file_summary(self) -> dict[str, Any]:
        """Aggregate summary of indexed codebase."""
        return {
            "root": str(self.root_dir),
            "total_files_parsed": self.parsed_files,
            "total_defined_symbols": len(self.definitions),
            "total_usage_references": sum(len(v) for v in self.usages.values()),
        }

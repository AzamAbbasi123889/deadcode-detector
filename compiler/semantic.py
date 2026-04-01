"""
Phase 3 — GRAMMAR / SEMANTIC ANALYSIS
Walks the AST using `ast.NodeVisitor`.
Collects all defined names: functions, classes, variables, imports.
Collects all used/referenced names throughout the code.
Maps every definition to its line number. Runs silently in the background.
"""

import ast
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple


@dataclass
class Definition:
    """A named entity defined in the source."""
    kind: str           # 'function', 'class', 'variable', 'import', 'import_from'
    name: str           # The identifier
    line: int           # Line where it is defined
    alias: str = ""     # For imports: the alias used (if any)
    module: str = ""    # For imports: the module name


@dataclass
class SemanticResult:
    """Result produced by the Semantic Analysis phase."""
    definitions: List[Definition] = field(default_factory=list)
    usages: Set[str] = field(default_factory=set)
    # Line-level variable assignments: {line: [names assigned]}
    assignments: Dict[int, List[str]] = field(default_factory=dict)
    # All names read (load context)
    reads: Set[str] = field(default_factory=set)


class _NameCollector(ast.NodeVisitor):
    """Internal visitor that collects definitions and usages from an AST."""

    def __init__(self):
        self.definitions: List[Definition] = []
        self.usages: Set[str] = set()
        self.assignments: Dict[int, List[str]] = {}
        self.reads: Set[str] = set()
        # Track function-scope argument names to avoid false UNUSED_VARIABLE hits
        self._param_names: Set[str] = set()
        # Track augmented-assign names — they also "read" the variable
        self._aug_assign_names: Set[str] = set()

    # ------------------------------------------------------------------ #
    #  Definitions
    # ------------------------------------------------------------------ #

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self.definitions.append(Definition(
            kind="function",
            name=node.name,
            line=node.lineno,
        ))
        # Collect parameter names so we don't flag them as unused vars
        for arg in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
            self._param_names.add(arg.arg)
        if node.args.vararg:
            self._param_names.add(node.args.vararg.arg)
        if node.args.kwarg:
            self._param_names.add(node.args.kwarg.arg)

        self.generic_visit(node)

    # Async functions treated identically
    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef):
        self.definitions.append(Definition(
            kind="class",
            name=node.name,
            line=node.lineno,
        ))
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            used_name = alias.asname if alias.asname else alias.name.split(".")[0]
            self.definitions.append(Definition(
                kind="import",
                name=used_name,
                line=node.lineno,
                alias=alias.asname or "",
                module=alias.name,
            ))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            if alias.name == "*":
                # Wildcard import — skip (cannot track usage)
                continue
            used_name = alias.asname if alias.asname else alias.name
            self.definitions.append(Definition(
                kind="import_from",
                name=used_name,
                line=node.lineno,
                alias=alias.asname or "",
                module=f"{module}.{alias.name}" if module else alias.name,
            ))
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign):
        """Simple assignment: a = ..., a, b = ..."""
        for target in node.targets:
            for name in _extract_names(target):
                self.definitions.append(Definition(
                    kind="variable",
                    name=name,
                    line=node.lineno,
                ))
                self.assignments.setdefault(node.lineno, []).append(name)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        """Annotated assignment: a: int = 5"""
        if isinstance(node.target, ast.Name):
            self.definitions.append(Definition(
                kind="variable",
                name=node.target.id,
                line=node.lineno,
            ))
            self.assignments.setdefault(node.lineno, []).append(node.target.id)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign):
        """Augmented assignment: a += 1 — counts as both read and write."""
        if isinstance(node.target, ast.Name):
            self._aug_assign_names.add(node.target.id)
            self.reads.add(node.target.id)
        self.generic_visit(node)

    # ------------------------------------------------------------------ #
    #  Usages
    # ------------------------------------------------------------------ #

    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, (ast.Load, ast.Del)):
            self.usages.add(node.id)
            self.reads.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        # obj.attr — mark 'obj' as used
        if isinstance(node.value, ast.Name):
            self.usages.add(node.value.id)
            self.reads.add(node.value.id)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Direct call: func()
        if isinstance(node.func, ast.Name):
            self.usages.add(node.func.id)
            self.reads.add(node.func.id)
        # Method call: obj.method()
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                self.usages.add(node.func.value.id)
                self.reads.add(node.func.value.id)
        self.generic_visit(node)


def _extract_names(target) -> List[str]:
    """Recursively extract all stored Name ids from an assignment target."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        names = []
        for elt in target.elts:
            names.extend(_extract_names(elt))
        return names
    return []


def run_semantic(tree: ast.AST) -> SemanticResult:
    """
    Phase 3 entry point.
    Walks the AST and collects all definitions and usages.

    Args:
        tree: A parsed ast.AST object from Phase 2.

    Returns:
        SemanticResult with definitions, usages, assignments, and reads.
    """
    collector = _NameCollector()
    collector.visit(tree)

    return SemanticResult(
        definitions=collector.definitions,
        usages=collector.usages,
        assignments=collector.assignments,
        reads=collector.reads,
    )

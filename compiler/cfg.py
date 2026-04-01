"""
Phase 4 — PARSER / CONTROL FLOW ANALYSIS
Builds a basic Control Flow Graph (CFG) from the AST.
Detects:
  - Unreachable code after return/break/continue/raise/sys.exit()
  - Functions/classes defined but never called or referenced
  - Variables assigned but never read
  - Imported modules never used
  - Conditions always True or always False (constant folding)
Runs silently in the background.
"""

import ast
from dataclasses import dataclass, field
from typing import List, Optional

from compiler.semantic import SemanticResult, Definition


# ------------------------------------------------------------------ #
#  Public data structures
# ------------------------------------------------------------------ #

@dataclass
class DeadCodeItem:
    """A single detected dead-code instance."""
    line: int
    snippet: str           # The raw source line (stripped)
    category: str          # e.g. UNUSED_FUNCTION, UNREACHABLE_CODE ...
    # Phase 5 will fill this in
    confidence: str = ""


@dataclass
class CFGResult:
    """Result produced by the Control Flow Analysis phase."""
    dead_items: List[DeadCodeItem] = field(default_factory=list)


# ------------------------------------------------------------------ #
#  Internal helpers
# ------------------------------------------------------------------ #

_TERMINATOR_NAMES = {"exit", "quit", "_exit"}   # builtins / os._exit etc.
_TERMINATOR_ATTRS = {"exit"}                      # sys.exit, os._exit


def _is_terminator(stmt: ast.stmt) -> bool:
    """Return True if `stmt` unconditionally exits the current block."""
    if isinstance(stmt, ast.Return):
        return True
    if isinstance(stmt, (ast.Raise, ast.Break, ast.Continue)):
        return True
    # sys.exit() / exit() / quit() call
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        call = stmt.value
        # exit() / quit()
        if isinstance(call.func, ast.Name) and call.func.id in _TERMINATOR_NAMES:
            return True
        # sys.exit() / os._exit()
        if isinstance(call.func, ast.Attribute):
            if call.func.attr in _TERMINATOR_ATTRS:
                return True
    return False


def _check_block_for_unreachable(
    stmts: List[ast.stmt],
    source_lines: List[str],
    dead_items: List[DeadCodeItem],
):
    """
    Scan a flat list of statements.
    After the first terminator, all subsequent statements are unreachable.
    Recurse into compound statements (if/for/while/with/try).
    """
    terminated = False
    for stmt in stmts:
        if terminated:
            # Everything after the terminator is unreachable
            line_no = stmt.lineno
            snippet = _get_line(source_lines, line_no)
            dead_items.append(DeadCodeItem(
                line=line_no,
                snippet=snippet,
                category="UNREACHABLE_CODE",
            ))
            # Do NOT recurse into unreachable children — we only flag the top node
            continue

        if _is_terminator(stmt):
            terminated = True
            continue

        # Recurse into sub-blocks of compound statements
        _recurse_compound(stmt, source_lines, dead_items)


def _recurse_compound(stmt: ast.stmt, source_lines, dead_items):
    """Recurse into compound statements to find nested unreachable code."""
    if isinstance(stmt, ast.If):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)
        _check_block_for_unreachable(stmt.orelse, source_lines, dead_items)

    elif isinstance(stmt, (ast.For, ast.AsyncFor)):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)
        _check_block_for_unreachable(stmt.orelse, source_lines, dead_items)

    elif isinstance(stmt, (ast.While,)):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)
        _check_block_for_unreachable(stmt.orelse, source_lines, dead_items)

    elif isinstance(stmt, (ast.With, ast.AsyncWith)):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)

    elif isinstance(stmt, ast.Try):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)
        for handler in stmt.handlers:
            _check_block_for_unreachable(handler.body, source_lines, dead_items)
        _check_block_for_unreachable(stmt.orelse, source_lines, dead_items)
        _check_block_for_unreachable(stmt.finalbody, source_lines, dead_items)

    elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)

    elif isinstance(stmt, ast.ClassDef):
        _check_block_for_unreachable(stmt.body, source_lines, dead_items)


def _get_line(source_lines: List[str], line_no: int) -> str:
    """Return the source line at `line_no` (1-indexed), stripped."""
    if 1 <= line_no <= len(source_lines):
        return source_lines[line_no - 1].rstrip()
    return ""


def _eval_constant_bool(node) -> Optional[bool]:
    """
    Try to evaluate a simple constant condition to True/False.
    Returns None if not a simple constant.
    """
    if isinstance(node, ast.Constant):
        try:
            return bool(node.value)
        except Exception:
            return None
    # NameConstant was merged into Constant in Python 3.8+; keep for safety
    return None


def _find_dead_conditions(
    tree: ast.AST,
    source_lines: List[str],
    dead_items: List[DeadCodeItem],
):
    """Walk AST for `if <constant>:` patterns."""
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            result = _eval_constant_bool(node.test)
            if result is False:
                # `if False:` — the body is a dead condition
                line_no = node.lineno
                snippet = _get_line(source_lines, line_no)
                dead_items.append(DeadCodeItem(
                    line=line_no,
                    snippet=snippet,
                    category="DEAD_CONDITION",
                ))
            elif result is True and node.orelse:
                # `if True: ... else: ...` — the else branch is dead
                # Flag the first statement of the else block
                first_else = node.orelse[0]
                line_no = first_else.lineno
                snippet = _get_line(source_lines, line_no)
                dead_items.append(DeadCodeItem(
                    line=line_no,
                    snippet=snippet,
                    category="DEAD_CONDITION",
                ))


# ------------------------------------------------------------------ #
#  Public entry point
# ------------------------------------------------------------------ #

def run_cfg(
    tree: ast.AST,
    semantic: SemanticResult,
    source_lines: List[str],
) -> CFGResult:
    """
    Phase 4 entry point.

    Args:
        tree:         Parsed AST from Phase 2.
        semantic:     SemanticResult from Phase 3.
        source_lines: List of raw source lines (no trailing newline).

    Returns:
        CFGResult containing all detected dead code items.
    """
    dead_items: List[DeadCodeItem] = []

    # ---- 1. Unreachable code (return/raise/break/continue/sys.exit) ---- #
    if isinstance(tree, ast.Module):
        _check_block_for_unreachable(tree.body, source_lines, dead_items)

    # ---- 2. Dead conditions (if False / if True with else) ------------- #
    _find_dead_conditions(tree, source_lines, dead_items)

    # ---- 3. Build fast lookup sets ------------------------------------- #
    used_names = semantic.usages | semantic.reads

    # Only definitions we want to check:
    defined_functions = [d for d in semantic.definitions if d.kind == "function"]
    defined_classes   = [d for d in semantic.definitions if d.kind == "class"]
    defined_imports   = [d for d in semantic.definitions if d.kind in ("import", "import_from")]
    defined_variables = [d for d in semantic.definitions if d.kind == "variable"]

    # Keep only the *last* definition per name (later assignment shadows earlier)
    # For unused-variable logic we track each one independently
    defined_func_names  = {d.name for d in defined_functions}
    defined_class_names = {d.name for d in defined_classes}

    # ---- 4. Unused functions ------------------------------------------- #
    for defn in defined_functions:
        # A function may call itself (recursion) — still counts as used
        if defn.name not in used_names or (
            used_names == {defn.name} and defn.name in defined_func_names
        ):
            # Check if the name appears *anywhere* in uses
            if defn.name not in used_names:
                dead_items.append(DeadCodeItem(
                    line=defn.line,
                    snippet=_get_line(source_lines, defn.line),
                    category="UNUSED_FUNCTION",
                ))

    # ---- 5. Unused classes --------------------------------------------- #
    for defn in defined_classes:
        if defn.name not in used_names:
            dead_items.append(DeadCodeItem(
                line=defn.line,
                snippet=_get_line(source_lines, defn.line),
                category="UNUSED_CLASS",
            ))

    # ---- 6. Unused imports --------------------------------------------- #
    for defn in defined_imports:
        if defn.name not in used_names:
            dead_items.append(DeadCodeItem(
                line=defn.line,
                snippet=_get_line(source_lines, defn.line),
                category="UNUSED_IMPORT",
            ))

    # ---- 7. Unused variables ------------------------------------------- #
    # Only flag simple module-level or function-level plain assignments
    # whose name is never read anywhere in the file.
    seen_var_names: set = set()
    for defn in defined_variables:
        name = defn.name
        # Skip dunder names, loop vars (too noisy), and already-seen names
        if name.startswith("_") or name in seen_var_names:
            continue
        # Skip names that are also function/class definitions (shadowing edge case)
        if name in defined_func_names or name in defined_class_names:
            continue
        # Skip names that appear as reads anywhere
        if name in semantic.reads:
            continue
        seen_var_names.add(name)
        dead_items.append(DeadCodeItem(
            line=defn.line,
            snippet=_get_line(source_lines, defn.line),
            category="UNUSED_VARIABLE",
        ))

    # De-duplicate by (line, category) — multiple phases may flag same line
    seen = set()
    unique_items = []
    for item in dead_items:
        key = (item.line, item.category)
        if key not in seen:
            seen.add(key)
            unique_items.append(item)

    unique_items.sort(key=lambda x: x.line)
    return CFGResult(dead_items=unique_items)

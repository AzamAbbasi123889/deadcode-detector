"""
Phase 2 — SYNTAX ANALYSIS
Parses the tokenized source using Python's built-in `ast.parse()`.
Builds the full Abstract Syntax Tree (AST) of the file.
Catches and reports syntax errors. Runs silently in the background.
"""

import ast
from dataclasses import dataclass
from typing import Optional


@dataclass
class SyntaxResult:
    """Result produced by the Syntax Analysis phase."""
    tree: Optional[ast.AST]       # The parsed AST (None on error)
    has_error: bool = False
    error_message: str = ""
    error_line: int = 0
    error_col: int = 0


def run_syntax(source_code: str, filename: str = "<unknown>") -> SyntaxResult:
    """
    Phase 2 entry point.
    Parses the source string into a Python AST.

    Args:
        source_code: Raw Python source as a string.
        filename:    Filename label used in error messages.

    Returns:
        SyntaxResult. If has_error is True, tree is None and error details are set.
    """
    try:
        tree = ast.parse(source_code, filename=filename, type_comments=False)
        return SyntaxResult(tree=tree)
    except SyntaxError as e:
        return SyntaxResult(
            tree=None,
            has_error=True,
            error_message=str(e.msg),
            error_line=e.lineno or 0,
            error_col=e.offset or 0,
        )
    except ValueError as e:
        # Can occur with null bytes in source
        return SyntaxResult(
            tree=None,
            has_error=True,
            error_message=str(e),
            error_line=0,
            error_col=0,
        )

#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║  PyDeadScan — Python Dead Code Detector CLI                     ║
║  A 6-phase compiler-pipeline dead code analysis tool            ║
╚══════════════════════════════════════════════════════════════════╝

Entry point.  Supports three commands:
  scan   <file>   — analyse and display dead code
  remove <file>   — analyse, then optionally strip dead code
  report <file>   — analyse and save a JSON report
"""

import sys
import os
import argparse

# ------------------------------------------------------------------ #
#  Make sure the project root is on sys.path so 'compiler.*' resolves
# ------------------------------------------------------------------ #
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# ── Compiler phases ────────────────────────────────────────────────── #
from compiler.lexer     import run_lexer
from compiler.syntax    import run_syntax
from compiler.semantic  import run_semantic
from compiler.cfg       import run_cfg
from compiler.optimizer import run_optimizer
from compiler.tac       import run_tac
from compiler.gc_phase  import generate_cleaned_source, removed_line_count

# ── Output helpers ─────────────────────────────────────────────────── #
from output.reporter import print_report, print_error, print_success, print_info
from output.exporter import export_json_report


# ================================================================== #
#  Pipeline runner                                                     #
# ================================================================== #

def _run_pipeline(filepath: str):
    """
    Execute all 6 compiler phases on the given file.

    Returns:
        (source_lines, tac_result, findings)  on success.
        None on failure (errors already printed).
    """
    # ── Read source file ───────────────────────────────────────── #
    if not os.path.isfile(filepath):
        print_error(f"File not found: {filepath}")
        return None

    if not filepath.endswith(".py"):
        print_error("Only Python (.py) files are supported.")
        return None

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
            source_code = fh.read()
    except OSError as e:
        print_error(f"Could not read file: {e}")
        return None

    if not source_code.strip():
        print_info("File is empty or contains only whitespace. Nothing to scan.")
        return None

    # ── Phase 1: Lexer ─────────────────────────────────────────── #
    try:
        lexer_result = run_lexer(source_code)
    except Exception as e:
        print_error(f"Lexer phase failed: {e}")
        return None

    # ── Phase 2: Syntax Analysis ───────────────────────────────── #
    syntax_result = run_syntax(source_code, filename=filepath)
    if syntax_result.has_error:
        print_error(
            f"Syntax error in {filepath} "
            f"(line {syntax_result.error_line}, col {syntax_result.error_col}): "
            f"{syntax_result.error_message}"
        )
        return None

    tree = syntax_result.tree
    source_lines = lexer_result.source_lines

    # ── Phase 3: Semantic Analysis ─────────────────────────────── #
    semantic_result = run_semantic(tree)

    # ── Phase 4: Control Flow / Dead Code Detection ────────────── #
    cfg_result = run_cfg(tree, semantic_result, source_lines)

    # ── Phase 5: Optimization (Classification & Scoring) ───────── #
    optimizer_result = run_optimizer(cfg_result)

    # ── Phase 6: TAC Code Generation ───────────────────────────── #
    tac_result = run_tac(optimizer_result, total_lines=lexer_result.total_lines)

    return source_lines, tac_result, optimizer_result.findings


# ================================================================== #
#  CLI commands                                                        #
# ================================================================== #

def cmd_scan(args):
    """Handle the 'scan' sub-command."""
    result = _run_pipeline(args.filepath)
    if result is None:
        sys.exit(1)
    _source_lines, tac_result, findings = result
    print_report(tac_result, findings)


def cmd_remove(args):
    """Handle the 'remove' sub-command."""
    result = _run_pipeline(args.filepath)
    if result is None:
        sys.exit(1)
    source_lines, tac_result, findings = result

    # Show the report first
    print_report(tac_result, findings)

    if not findings:
        return

    # Interactive prompt
    try:
        answer = input("Do you want to remove ALL dead code lines? (yes/no): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        print_info("Aborted.")
        return

    if answer in ("yes", "y"):
        cleaned = generate_cleaned_source(source_lines, findings)
        removed = removed_line_count(findings)
        remaining = len(source_lines) - removed

        basename = os.path.splitext(os.path.basename(args.filepath))[0]
        out_dir  = os.path.dirname(os.path.abspath(args.filepath))
        out_path = os.path.join(out_dir, f"{basename}_cleaned.py")

        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(cleaned)

        print()
        print_success(f"Cleaned file saved as: {out_path}")
        print_info(f"Removed {removed} lines. Remaining: {remaining} lines.")
    else:
        print_info("No changes made.")


def cmd_report(args):
    """Handle the 'report' sub-command."""
    result = _run_pipeline(args.filepath)
    if result is None:
        sys.exit(1)
    _source_lines, tac_result, findings = result

    report_path = export_json_report(args.filepath, tac_result, findings)
    print_report(tac_result, findings)
    print_success(f"Report saved to: {report_path}")


# ================================================================== #
#  Argument parser                                                     #
# ================================================================== #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pydeadscan",
        description=(
            "PyDeadScan — Python Dead Code Detector CLI\n"
            "A 6-phase compiler-pipeline tool that scans Python files\n"
            "for unused imports, functions, classes, variables,\n"
            "unreachable code, and dead conditions."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ── scan ───────────────────────────────────────────────────── #
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan a Python file for dead code and display a report.",
    )
    scan_parser.add_argument("filepath", help="Path to the .py file to scan.")
    scan_parser.set_defaults(func=cmd_scan)

    # ── remove ─────────────────────────────────────────────────── #
    remove_parser = subparsers.add_parser(
        "remove",
        help="Scan and optionally remove dead code from a Python file.",
    )
    remove_parser.add_argument("filepath", help="Path to the .py file to clean.")
    remove_parser.set_defaults(func=cmd_remove)

    # ── report ─────────────────────────────────────────────────── #
    report_parser = subparsers.add_parser(
        "report",
        help="Scan a Python file and save a JSON dead code report.",
    )
    report_parser.add_argument("filepath", help="Path to the .py file to report on.")
    report_parser.set_defaults(func=cmd_report)

    return parser


# ================================================================== #
#  Main entry point                                                    #
# ================================================================== #

def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()

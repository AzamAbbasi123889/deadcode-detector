"""
Terminal Output Formatting
Uses `rich` for pretty tables, panels, and colored output.
Falls back to `colorama` for basic color if rich is unavailable.
"""

import sys
from typing import List, Dict
from collections import Counter

from compiler.optimizer import Finding
from compiler.tac import TACResult

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False


# ------------------------------------------------------------------ #
#  Colour helpers
# ------------------------------------------------------------------ #

_CONFIDENCE_COLORS = {
    "HIGH":   "red",
    "MEDIUM": "yellow",
    "LOW":    "cyan",
}

_COLORAMA_MAP = {
    "HIGH":   Fore.RED if HAS_COLORAMA else "",
    "MEDIUM": Fore.YELLOW if HAS_COLORAMA else "",
    "LOW":    Fore.CYAN if HAS_COLORAMA else "",
}


def _reset() -> str:
    return Style.RESET_ALL if HAS_COLORAMA else ""


def _make_console() -> "Console":
    """Create a Rich Console that won't choke on Windows legacy terminals."""
    return Console(force_terminal=True, highlight=False)


# ------------------------------------------------------------------ #
#  Rich-based reporter (preferred)
# ------------------------------------------------------------------ #

def _report_rich(tac: TACResult, findings: List[Finding]):
    """Display report using the rich library."""
    console = _make_console()

    # -- Header panel -------------------------------------------------- #
    console.print()
    console.print(Panel.fit(
        "[bold white]PyDeadScan -- Dead Code Report[/bold white]",
        border_style="bright_cyan",
        padding=(1, 4),
    ))
    console.print()

    if not findings:
        console.print(Panel(
            "[bold green][OK]  No dead code detected! Your code is clean.[/bold green]",
            border_style="green",
        ))
        console.print()
        return

    # -- Findings table ------------------------------------------------ #
    findings_table = Table(
        title="Dead Code Findings",
        box=box.ROUNDED,
        show_lines=True,
        title_style="bold bright_white",
        border_style="bright_blue",
        header_style="bold bright_white on dark_blue",
        pad_edge=True,
    )
    findings_table.add_column("LINE", justify="right", style="bold", width=8)
    findings_table.add_column("CATEGORY", width=22)
    findings_table.add_column("CONFIDENCE", justify="center", width=12)
    findings_table.add_column("CODE SNIPPET", ratio=1)

    for f in findings:
        color = _CONFIDENCE_COLORS.get(f.confidence, "white")
        findings_table.add_row(
            str(f.line),
            f"[{color}]{f.category}[/{color}]",
            f"[bold {color}]{f.confidence}[/bold {color}]",
            f"[dim]{f.snippet.strip()}[/dim]",
        )

    console.print(findings_table)
    console.print()

    # -- Summary table ------------------------------------------------- #
    counter: Dict[str, int] = Counter(f.category for f in findings)
    summary_table = Table(
        title="Summary by Category",
        box=box.ROUNDED,
        border_style="bright_magenta",
        header_style="bold bright_white on dark_blue",
        title_style="bold bright_white",
    )
    summary_table.add_column("Category", width=22)
    summary_table.add_column("Count", justify="center", width=8)

    for cat in sorted(counter.keys()):
        summary_table.add_row(cat, str(counter[cat]))

    console.print(summary_table)
    console.print()

    # -- Footer -------------------------------------------------------- #
    total = tac.total_lines
    dead = tac.dead_line_count
    pct = (dead / total * 100) if total > 0 else 0
    console.print(Panel(
        f"[bold]Total Dead Code Lines:[/bold]  [bold red]{dead}[/bold red] / {total}  "
        f"([bright_yellow]{pct:.1f}%[/bright_yellow])",
        border_style="bright_cyan",
    ))
    console.print()


# ------------------------------------------------------------------ #
#  Colorama fallback reporter
# ------------------------------------------------------------------ #

def _report_colorama(tac: TACResult, findings: List[Finding]):
    """Display report using basic colorama colours + ASCII tables."""
    print()
    print("=" * 80)
    print("  PyDeadScan -- Dead Code Report")
    print("=" * 80)
    print()

    if not findings:
        print("  [OK]  No dead code detected! Your code is clean.")
        print()
        return

    header = f"{'LINE':>7}  | {'CATEGORY':<20} | {'CONFIDENCE':<10} | CODE SNIPPET"
    print(header)
    print("-" * 80)

    for f in findings:
        color = _COLORAMA_MAP.get(f.confidence, "")
        rst = _reset()
        print(
            f"{f.line:>7}  | {color}{f.category:<20}{rst} | "
            f"{color}{f.confidence:<10}{rst} | {f.snippet.strip()}"
        )

    print("-" * 80)
    print()

    # Summary
    counter = Counter(f.category for f in findings)
    print("  Summary by Category:")
    print(f"  {'Category':<22} {'Count':>6}")
    print(f"  {'-'*22} {'-'*6}")
    for cat in sorted(counter.keys()):
        print(f"  {cat:<22} {counter[cat]:>6}")
    print()

    total = tac.total_lines
    dead = tac.dead_line_count
    pct = (dead / total * 100) if total > 0 else 0
    print(f"  Total Dead Code Lines: {dead} / {total}  ({pct:.1f}%)")
    print("=" * 80)
    print()


# ------------------------------------------------------------------ #
#  Public API
# ------------------------------------------------------------------ #

def print_report(tac: TACResult, findings: List[Finding]):
    """
    Print the dead code scan report to the terminal.
    Uses rich if available, otherwise falls back to colorama.
    """
    if HAS_RICH:
        _report_rich(tac, findings)
    else:
        _report_colorama(tac, findings)


def print_error(message: str):
    """Print a formatted error message."""
    if HAS_RICH:
        console = _make_console()
        console.print(Panel(
            f"[bold red]ERROR:[/bold red] {message}",
            border_style="red",
        ))
    else:
        color = _COLORAMA_MAP.get("HIGH", "")
        rst = _reset()
        print(f"\n{color}ERROR:{rst} {message}\n")


def print_success(message: str):
    """Print a formatted success message."""
    if HAS_RICH:
        console = _make_console()
        console.print(f"[bold green][OK]  {message}[/bold green]")
    else:
        print(f"[OK]  {message}")


def print_info(message: str):
    """Print a formatted info message."""
    if HAS_RICH:
        console = _make_console()
        console.print(f"[bright_cyan]{message}[/bright_cyan]")
    else:
        color = _COLORAMA_MAP.get("LOW", "")
        rst = _reset()
        print(f"{color}{message}{rst}")

"""
Phase 6 — TAC (Three Address Code) / CODE GENERATION
Generates a simple TAC-style internal report of dead code items.
Used internally to produce the final structured output.
Format: [LINE_NO] | [CATEGORY] | [CONFIDENCE] | [CODE_SNIPPET]
Runs silently in the background.
"""

from dataclasses import dataclass, field
from typing import List

from compiler.optimizer import Finding, OptimizerResult


@dataclass
class TACEntry:
    """A single TAC-style record for one dead code finding."""
    line_no: int
    category: str
    confidence: str
    snippet: str

    def to_string(self) -> str:
        """Format as a pipe-delimited TAC line."""
        return (
            f"[{self.line_no:>5}] | "
            f"{self.category:<20} | "
            f"{self.confidence:<6} | "
            f"{self.snippet}"
        )


@dataclass
class TACResult:
    """Result produced by the TAC / Code Generation phase."""
    entries: List[TACEntry] = field(default_factory=list)
    total_lines: int = 0          # total lines in the source file
    dead_line_count: int = 0      # number of dead lines found

    def render(self) -> str:
        """Return the full TAC report as a printable string."""
        lines = [
            "=" * 80,
            "  PyDeadScan — TAC Internal Report",
            "=" * 80,
            f"  Total Source Lines : {self.total_lines}",
            f"  Dead Code Lines    : {self.dead_line_count}",
            "=" * 80,
            f"{'LINE':>7} | {'CATEGORY':<20} | {'CONF':<6} | SNIPPET",
            "-" * 80,
        ]
        for entry in self.entries:
            lines.append(entry.to_string())
        lines.append("=" * 80)
        return "\n".join(lines)


def run_tac(optimizer_result: OptimizerResult, total_lines: int) -> TACResult:
    """
    Phase 6 entry point.
    Converts optimizer findings into TAC entries.

    Args:
        optimizer_result: OptimizerResult from Phase 5.
        total_lines:      Total number of lines in the scanned source file.

    Returns:
        TACResult with all TAC entries ready for output/export.
    """
    entries: List[TACEntry] = []

    for finding in optimizer_result.findings:
        entries.append(TACEntry(
            line_no=finding.line,
            category=finding.category,
            confidence=finding.confidence,
            snippet=finding.snippet,
        ))

    return TACResult(
        entries=entries,
        total_lines=total_lines,
        dead_line_count=len(entries),
    )

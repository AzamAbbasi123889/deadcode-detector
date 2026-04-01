"""
GARBAGE COLLECTION PHASE
After all 6 compiler phases complete, produces a cleaned version of
the source code with all detected dead code lines removed.
Preserves indentation, blank lines between live blocks, and comments
attached to live code.
"""

from typing import List, Set

from compiler.optimizer import Finding


def generate_cleaned_source(
    source_lines: List[str],
    findings: List[Finding],
    remove_confidence: Set[str] = None,
) -> str:
    """
    Produce a cleaned copy of the source with dead code lines removed.

    Args:
        source_lines:      Original source lines (0-indexed list).
        findings:          List of Finding objects from Phase 5.
        remove_confidence: Set of confidence levels to remove.
                           Defaults to {"HIGH", "MEDIUM"}.

    Returns:
        Cleaned source as a string.
    """
    if remove_confidence is None:
        remove_confidence = {"HIGH", "MEDIUM"}

    # Build set of 1-indexed line numbers to remove
    lines_to_remove: Set[int] = set()
    for f in findings:
        if f.confidence in remove_confidence:
            lines_to_remove.add(f.line)

    cleaned: List[str] = []
    prev_was_blank = False

    for idx, line in enumerate(source_lines):
        line_no = idx + 1  # 1-indexed

        if line_no in lines_to_remove:
            # Skip this line entirely
            continue

        # Collapse multiple consecutive blank lines into one
        is_blank = line.strip() == ""
        if is_blank and prev_was_blank:
            continue

        cleaned.append(line)
        prev_was_blank = is_blank

    # Strip trailing blank lines
    while cleaned and cleaned[-1].strip() == "":
        cleaned.pop()

    return "\n".join(cleaned) + "\n"


def removed_line_count(
    findings: List[Finding],
    remove_confidence: Set[str] = None,
) -> int:
    """Return the count of lines that would be removed."""
    if remove_confidence is None:
        remove_confidence = {"HIGH", "MEDIUM"}
    return sum(1 for f in findings if f.confidence in remove_confidence)

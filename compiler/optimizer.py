"""
Phase 5 — OPTIMIZATION ANALYSIS (Dead Code Classification)
Classifies all detected dead code items into categories and assigns
a confidence score (HIGH / MEDIUM / LOW) to each finding.
Runs silently in the background.
"""

from dataclasses import dataclass, field
from typing import List

from compiler.cfg import DeadCodeItem, CFGResult


# ------------------------------------------------------------------ #
#  Confidence rules
# ------------------------------------------------------------------ #

# Per-category base confidence
_CATEGORY_CONFIDENCE = {
    "UNREACHABLE_CODE": "HIGH",
    "UNUSED_FUNCTION":  "HIGH",
    "UNUSED_CLASS":     "HIGH",
    "UNUSED_IMPORT":    "HIGH",
    "UNUSED_VARIABLE":  "MEDIUM",
    "DEAD_CONDITION":   "HIGH",
}

# Names that commonly appear in __all__, decorators, or dynamic dispatch:
# lower confidence for them.
_DYNAMIC_INDICATORS = {
    "__all__",
    "__init__",
    "__main__",
    "__enter__",
    "__exit__",
    "__repr__",
    "__str__",
    "__call__",
}


@dataclass
class Finding:
    """Fully classified dead code finding (output of Phase 5)."""
    line: int
    category: str
    confidence: str      # HIGH | MEDIUM | LOW
    snippet: str


@dataclass
class OptimizerResult:
    """Result produced by the Optimization phase."""
    findings: List[Finding] = field(default_factory=list)


def _assign_confidence(item: DeadCodeItem) -> str:
    """
    Apply heuristics to decide confidence level.

    Rules (in priority order):
    1. UNREACHABLE_CODE / DEAD_CONDITION  → always HIGH
    2. UNUSED_IMPORT                      → always HIGH
    3. Snippet mentions a dunder name     → LOW
    4. UNUSED_VARIABLE snippet looks like a loop variable → MEDIUM
    5. Default from _CATEGORY_CONFIDENCE
    """
    category = item.category
    snippet  = item.snippet.strip()

    # Rule 1 – always high
    if category in ("UNREACHABLE_CODE", "DEAD_CONDITION", "UNUSED_IMPORT"):
        return "HIGH"

    # Rule 3 – dunder methods/names
    for dunder in _DYNAMIC_INDICATORS:
        if dunder in snippet:
            return "LOW"

    # Rule 4 – if the snippet looks like a simple loop-variable assignment
    if category == "UNUSED_VARIABLE":
        # e.g. "for i in range(...):" — loop vars flagged as MEDIUM
        if snippet.lstrip().startswith("for "):
            return "MEDIUM"

    return _CATEGORY_CONFIDENCE.get(category, "MEDIUM")


def run_optimizer(cfg_result: CFGResult) -> OptimizerResult:
    """
    Phase 5 entry point.
    Takes the raw dead code items from Phase 4 and enriches each with
    a confidence score and canonical category label.

    Args:
        cfg_result: CFGResult from Phase 4.

    Returns:
        OptimizerResult with a list of fully classified Finding objects.
    """
    findings: List[Finding] = []

    for item in cfg_result.dead_items:
        confidence = _assign_confidence(item)
        findings.append(Finding(
            line=item.line,
            category=item.category,
            confidence=confidence,
            snippet=item.snippet,
        ))

    return OptimizerResult(findings=findings)

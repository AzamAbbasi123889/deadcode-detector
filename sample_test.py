"""
╔══════════════════════════════════════════════════════════════════╗
║  sample_test.py — Intentional Dead Code Samples                 ║
║  Used to test PyDeadScan across all 6 dead code categories      ║
╚══════════════════════════════════════════════════════════════════╝

Categories exercised:
  1. UNUSED_IMPORT
  2. UNUSED_FUNCTION
  3. UNUSED_CLASS
  4. UNUSED_VARIABLE
  5. UNREACHABLE_CODE
  6. DEAD_CONDITION
"""

# ── UNUSED_IMPORT (3 instances) ──────────────────────────────────── #
import os                          # Used below
import sys                         # UNUSED — never referenced
import json                        # UNUSED — never referenced
from collections import OrderedDict  # UNUSED — never referenced

# ── UNUSED_VARIABLE (4 instances) ────────────────────────────────── #
unused_config = {"debug": True}     # UNUSED — assigned, never read
temp_data = [1, 2, 3]              # UNUSED — assigned, never read
magic_number = 42                  # UNUSED — assigned, never read


# ── A function that IS used (should NOT be flagged) ──────────────── #
def greet(name: str) -> str:
    """Return a greeting string."""
    return f"Hello, {name}!"


# ── UNUSED_FUNCTION (2 instances) ────────────────────────────────── #
def helper_old():
    """An old helper that nobody calls any more."""
    print("I am never called")
    return True


def deprecated_calc(a, b):
    """Deprecated calculation function — never invoked."""
    result = a * b + 100
    return result


# ── UNUSED_CLASS (2 instances) ───────────────────────────────────── #
class LegacyParser:
    """A parser class that is defined but never instantiated or referenced."""

    def __init__(self):
        self.data = []

    def parse(self, text):
        return text.split(",")


class OldFormatter:
    """Formatter nobody uses."""

    def format(self, value):
        return str(value).upper()


# ── UNREACHABLE_CODE (5 instances) ───────────────────────────────── #
def compute_sum(a, b):
    """Compute sum — has unreachable code after return."""
    total = a + b
    return total
    extra = total * 2               # UNREACHABLE
    print("This never runs")        # UNREACHABLE


def check_value(x):
    """Has unreachable code after raise."""
    if x < 0:
        raise ValueError("Negative!")
        print("After raise")        # UNREACHABLE
    return x


def loop_example():
    """Has unreachable code after break."""
    for i in range(10):
        if i == 5:
            break
            print("After break")    # UNREACHABLE
        print(i)
    return "done"


# ── DEAD_CONDITION (1 instance) ──────────────────────────────────── #
def conditional_example():
    """Contains an if-False dead condition."""
    x = 10
    if False:                        # DEAD_CONDITION — body never runs
        x = x + 999
    return x


# ── Live code that exercises used symbols ────────────────────────── #
def main():
    """Main function — this IS used."""
    # Uses os (so 'import os' is live)
    cwd = os.getcwd()
    print(f"Working directory: {cwd}")

    # Uses greet (so greet is live)
    message = greet("PyDeadScan")
    print(message)

    # Uses compute_sum
    print(f"Sum: {compute_sum(3, 7)}")

    # Uses check_value
    print(f"Value: {check_value(5)}")

    # Uses loop_example
    print(f"Loop: {loop_example()}")

    # Uses conditional_example
    print(f"Conditional: {conditional_example()}")


# This ensures 'main' is called, so it is live
if __name__ == "__main__":
    main()


# ── One more UNUSED_VARIABLE at module level ─────────────────────── #
leftover = "this is never used"     # UNUSED

# PyDeadScan — Python Dead Code Detector CLI

A 6-phase compiler-pipeline tool that scans Python files for dead code. All compiler phases run automatically — the user only interacts with the final report and the option to remove dead code.

---

## Features

| Category | Description |
|---|---|
| `UNUSED_IMPORT` | Import statements never referenced |
| `UNUSED_FUNCTION` | Functions defined but never called |
| `UNUSED_CLASS` | Classes defined but never instantiated/referenced |
| `UNUSED_VARIABLE` | Variables assigned but never read |
| `UNREACHABLE_CODE` | Code after `return`, `raise`, `break`, `continue`, `sys.exit()` |
| `DEAD_CONDITION` | Branches that can never execute (e.g. `if False:`) |

---

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Scan a file
```bash
python main.py scan sample_test.py
```

### Remove dead code (interactive)
```bash
python main.py remove sample_test.py
```

### Export JSON report
```bash
python main.py report sample_test.py
```

### Help
```bash
python main.py --help
```

---

## Project Structure

```
pydeadscan/
├── main.py                  # CLI entry point
├── compiler/
│   ├── lexer.py             # Phase 1: Tokenization
│   ├── syntax.py            # Phase 2: AST parsing
│   ├── semantic.py          # Phase 3: Name collection
│   ├── cfg.py               # Phase 4: Control flow analysis
│   ├── optimizer.py         # Phase 5: Dead code classification
│   ├── tac.py               # Phase 6: TAC report generation
│   └── gc_phase.py          # Garbage collection (cleaned source)
├── output/
│   ├── reporter.py          # Terminal output formatting
│   └── exporter.py          # JSON report file generation
├── sample_test.py           # Test file with intentional dead code
├── requirements.txt
└── README.md
```

---

## Compiler Phases (all automatic)

1. **Lexer** — tokenises source using Python's `tokenize` module
2. **Syntax Analysis** — builds AST via `ast.parse()`
3. **Semantic Analysis** — collects definitions and usages
4. **Control Flow Analysis** — detects unreachable code, unused symbols
5. **Optimisation** — classifies findings and assigns confidence (HIGH/MEDIUM/LOW)
6. **TAC Code Generation** — produces structured internal report

---

## Requirements

- Python 3.10+
- `colorama`
- `rich`

"""
PyDeadScan — Flask API Server
Wraps all 6 compiler phases and exposes them via REST endpoints.
"""

import sys
import os
import json
import tempfile

# Ensure project root is on path
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from compiler.lexer import run_lexer
from compiler.syntax import run_syntax
from compiler.semantic import run_semantic
from compiler.cfg import run_cfg
from compiler.optimizer import run_optimizer
from compiler.tac import run_tac
from compiler.gc_phase import generate_cleaned_source, removed_line_count

app = Flask(__name__, static_folder="frontend", static_url_path="")
CORS(app)


# ------------------------------------------------------------------ #
#  Pipeline runner (reusable)
# ------------------------------------------------------------------ #

def _run_pipeline(source_code: str, filename: str = "input.py"):
    """Run all 6 compiler phases. Returns dict with results or error."""
    if not source_code.strip():
        return {"error": "Source code is empty.", "phase": 0}

    # Phase 1: Lexer
    try:
        lexer_result = run_lexer(source_code)
    except Exception as e:
        return {"error": f"Lexer error: {e}", "phase": 1}

    # Phase 2: Syntax
    syntax_result = run_syntax(source_code, filename=filename)
    if syntax_result.has_error:
        return {
            "error": f"Syntax error at line {syntax_result.error_line}, col {syntax_result.error_col}: {syntax_result.error_message}",
            "phase": 2,
            "error_line": syntax_result.error_line,
        }

    tree = syntax_result.tree
    source_lines = lexer_result.source_lines

    # Phase 3: Semantic
    semantic_result = run_semantic(tree)

    # Phase 4: CFG
    cfg_result = run_cfg(tree, semantic_result, source_lines)

    # Phase 5: Optimizer
    optimizer_result = run_optimizer(cfg_result)

    # Phase 6: TAC
    tac_result = run_tac(optimizer_result, total_lines=lexer_result.total_lines)

    # Build findings list
    findings = []
    for f in optimizer_result.findings:
        findings.append({
            "line": f.line,
            "category": f.category,
            "confidence": f.confidence,
            "snippet": f.snippet.strip(),
        })

    # Category summary
    from collections import Counter
    cat_counter = Counter(f["category"] for f in findings)
    summary = [{"category": k, "count": v} for k, v in sorted(cat_counter.items())]

    # Tokens from Phase 1 (for pipeline visualization)
    token_count = len(lexer_result.tokens)

    # Definitions & usages from Phase 3
    definitions_count = len(semantic_result.definitions)
    usages_count = len(semantic_result.usages)

    return {
        "success": True,
        "total_lines": tac_result.total_lines,
        "dead_code_lines": tac_result.dead_line_count,
        "findings": findings,
        "summary": summary,
        "source_lines": source_lines,
        "pipeline_stats": {
            "tokens": token_count,
            "definitions": definitions_count,
            "usages": usages_count,
            "dead_items_raw": len(cfg_result.dead_items),
        },
    }


def _generate_clean(source_code: str, findings_data):
    """Generate cleaned source from findings."""
    from compiler.optimizer import Finding
    source_lines = source_code.splitlines()
    findings = [
        Finding(
            line=f["line"],
            category=f["category"],
            confidence=f["confidence"],
            snippet=f["snippet"],
        )
        for f in findings_data
    ]
    cleaned = generate_cleaned_source(source_lines, findings)
    removed = removed_line_count(findings)
    remaining = len(source_lines) - removed
    return cleaned, removed, remaining


# ------------------------------------------------------------------ #
#  Routes
# ------------------------------------------------------------------ #

@app.route("/")
def index():
    return send_from_directory("frontend", "index.html")


@app.route("/api/scan", methods=["POST"])
def api_scan():
    """Scan source code and return dead code findings."""
    data = request.get_json(force=True)
    source = data.get("source", "")
    filename = data.get("filename", "input.py")

    result = _run_pipeline(source, filename)
    return jsonify(result)


@app.route("/api/remove", methods=["POST"])
def api_remove():
    """Generate cleaned source with dead code removed."""
    data = request.get_json(force=True)
    source = data.get("source", "")
    findings = data.get("findings", [])

    if not source.strip():
        return jsonify({"error": "No source code provided."})

    cleaned, removed, remaining = _generate_clean(source, findings)
    return jsonify({
        "cleaned_source": cleaned,
        "removed_lines": removed,
        "remaining_lines": remaining,
    })


@app.route("/api/report", methods=["POST"])
def api_report():
    """Generate a full JSON report."""
    data = request.get_json(force=True)
    source = data.get("source", "")
    filename = data.get("filename", "input.py")

    result = _run_pipeline(source, filename)
    if "error" in result:
        return jsonify(result)

    report = {
        "file": filename,
        "total_lines": result["total_lines"],
        "dead_code_lines": result["dead_code_lines"],
        "findings": result["findings"],
        "summary": result["summary"],
    }
    return jsonify({"report": report})


# ------------------------------------------------------------------ #
#  Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    print("\n  PyDeadScan Web UI running at: http://localhost:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)

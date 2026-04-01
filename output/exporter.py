"""
JSON / TXT Report File Exporter
Saves a full structured dead code report as a .json file.
"""

import json
import os
from typing import List

from compiler.optimizer import Finding
from compiler.tac import TACResult


def export_json_report(
    filepath: str,
    tac: TACResult,
    findings: List[Finding],
) -> str:
    """
    Export a structured JSON report.

    Args:
        filepath:  Path of the original scanned file.
        tac:       TACResult from Phase 6.
        findings:  List of Finding from Phase 5.

    Returns:
        Absolute path of the written report file.
    """
    basename = os.path.splitext(os.path.basename(filepath))[0]
    report_path = os.path.join(
        os.path.dirname(os.path.abspath(filepath)),
        f"{basename}_deadcode_report.json",
    )

    report = {
        "file": os.path.basename(filepath),
        "total_lines": tac.total_lines,
        "dead_code_lines": tac.dead_line_count,
        "findings": [
            {
                "line": f.line,
                "category": f.category,
                "confidence": f.confidence,
                "snippet": f.snippet.strip(),
            }
            for f in findings
        ],
    }

    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    return report_path

#!/usr/bin/env python3
"""Validate result.json against the literature-structured-notes envelope.

Usage:
    python validate_result.py <path-to-result.json> [--warn]

Exit code:
    0  envelope is valid (hard requirements met; warnings may be printed)
    1  a hard requirement is missing/malformed, or the file cannot be read/parsed

Hard requirements:
    case_id (non-empty string), status (in enum), result (dict), sources (dict),
    uncertainty (dict), change_record (list).

Everything else only produces warnings, so a task-specific result.json that adds
its own output_contract fields is not rejected.

This script uses only the Python standard library.
"""
import json
import sys

STATUS_ENUM = {"success", "partial", "failed", "stuck"}
HARD_KEYS = ("case_id", "status", "result", "sources", "uncertainty", "change_record")


def main(argv):
    if not argv:
        print("error: missing result.json path", file=sys.stderr)
        return 2
    path = argv[0]
    warn = "--warn" in argv[1:]

    try:
        # utf-8-sig tolerates a UTF-8 BOM that some Windows editors add.
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"error: file not found: {path}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"error: invalid JSON in {path}: {e}", file=sys.stderr)
        return 1

    if not isinstance(data, dict):
        print("error: top-level value must be a JSON object", file=sys.stderr)
        return 1

    problems = []

    for key in HARD_KEYS:
        if key not in data:
            problems.append(f"missing required field: {key}")

    if "case_id" in data and not (isinstance(data["case_id"], str) and data["case_id"].strip()):
        problems.append("case_id must be a non-empty string")

    if "status" in data and data["status"] not in STATUS_ENUM:
        problems.append(f"status must be one of {sorted(STATUS_ENUM)}, got {data['status']!r}")
    if "status" in data and data["status"] != "success" and not data.get("status_reason"):
        problems.append("non-success status should include status_reason")

    if "result" in data and not isinstance(data["result"], dict):
        problems.append("result must be an object")
    if "sources" in data and not isinstance(data["sources"], dict):
        problems.append("sources must be an object")
    if "uncertainty" in data and not isinstance(data["uncertainty"], dict):
        problems.append("uncertainty must be an object")
    if "change_record" in data and not isinstance(data["change_record"], list):
        problems.append("change_record must be a list")

    if problems:
        for p in problems:
            print(f"error: {p}", file=sys.stderr)
        return 1

    # Warnings only.
    warnings = []
    ev = data.get("evidence")
    if not isinstance(ev, list) or not ev:
        warnings.append("evidence is empty; key conclusions should carry anchors")
    else:
        for i, item in enumerate(ev):
            if not isinstance(item, dict) or not isinstance(item.get("anchor"), dict):
                warnings.append(f"evidence[{i}] lacks an anchor object")

    if not data.get("uncertainty"):
        warnings.append("uncertainty is empty; report not_reported/uncertain/inferred where applicable")

    if warn:
        for w in warnings:
            print(f"warning: {w}")
    else:
        if warnings:
            print(f"ok: {path} ({len(warnings)} warning(s)); rerun with --warn to list them")
        else:
            print(f"ok: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Validate structured notes and independently verify their source anchors.

Examples:
    python validate_result.py /app/output/result.json --warn
    python validate_result.py /app/output/result.json \
        --pages /app/work/paper-pages.json --case /input/case.json \
        --report /app/output/verification.json

Hard checks: JSON/envelope shape, status, case_id match when --case is given,
output_contract field coverage, and (when --pages is given) page/block/quote
verification for every anchor anywhere in the document.

Exit codes: 0 = valid, 1 = validation/read failure, 2 = bad command line.
Only the Python standard library is used.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

STATUS_ENUM = {"success", "partial", "failed", "stuck"}
HARD_KEYS = ("case_id", "status", "result", "sources", "uncertainty", "change_record")
CARD_KEYS = ("research_question", "key_findings", "conclusions", "limitations", "premises_for_conclusions")
NUMBER = re.compile(r"(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?")


def load_json(path):
    # utf-8-sig tolerates a UTF-8 BOM that some Windows editors add.
    with open(path, "r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def nonempty(value):
    return value is not None and value != "" and value != [] and value != {}


def canonical(value):
    """Normalize extraction whitespace without changing wording or digits."""
    text = unicodedata.normalize("NFKC", str(value)).replace("\u00ad", "")
    text = re.sub(r"-\s*\n\s*", "", text)  # PDF line-break hyphenation
    return re.sub(r"\s+", " ", text).strip()


def page_numbers(value):
    if isinstance(value, bool):
        return []
    if isinstance(value, int):
        return [value]
    if isinstance(value, str):
        match = re.fullmatch(r"\s*(\d+)\s*[-–—]\s*(\d+)\s*", value)
        if match:
            start, end = int(match.group(1)), int(match.group(2))
            return list(range(start, end + 1)) if start <= end else []
        match = re.search(r"\d+", value)
        return [int(match.group())] if match else []
    return []


def collect_anchors(node, path="$", parent=None, found=None):
    if found is None:
        found = []
    if isinstance(node, dict):
        if isinstance(node.get("anchor"), dict):
            found.append((path + ".anchor", node["anchor"], node))
        for key, value in node.items():
            collect_anchors(value, f"{path}.{key}", node, found)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            collect_anchors(value, f"{path}[{index}]", parent, found)
    return found


def contract_fields(case):
    contract = case.get("output_contract") if isinstance(case, dict) else None
    if isinstance(contract, list):
        return [item for item in contract if isinstance(item, str)]
    if isinstance(contract, dict):
        for key in ("fields", "required"):
            if isinstance(contract.get(key), list):
                return [item for item in contract[key] if isinstance(item, str)]
        if isinstance(contract.get("properties"), dict):
            return list(contract["properties"])
    return []


def field_present(data, dotted):
    parts = dotted.split(".")
    roots = [data]
    if isinstance(data.get("result"), dict):
        roots.append(data["result"])
    for root in roots:
        current = root
        ok = True
        for part in parts:
            if not isinstance(current, dict) or part not in current:
                ok = False
                break
            current = current[part]
        if ok:
            # Contract coverage means the field is present. Empty lists/objects can be
            # honest results (e.g. no conflicts reported) and must not force fabrication.
            return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", help="Path to result.json")
    parser.add_argument("--pages", help="paper-pages.json produced by prepare_paper.py")
    parser.add_argument("--case", help="Original case.json for case_id and output_contract checks")
    parser.add_argument("--report", help="Write a machine-readable verification report here")
    parser.add_argument("--warn", action="store_true", help="Print warnings in text mode")
    args = parser.parse_args(argv)

    errors, warnings = [], []
    try:
        data = load_json(args.result)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read valid JSON from {args.result}: {exc}", file=sys.stderr)
        return 1
    if not isinstance(data, dict):
        print("error: top-level value must be a JSON object", file=sys.stderr)
        return 1

    for key in HARD_KEYS:
        if key not in data:
            errors.append(f"missing required field: {key}")
    if "case_id" in data and not (isinstance(data["case_id"], str) and data["case_id"].strip()):
        errors.append("case_id must be a non-empty string")
    if "status" in data and data["status"] not in STATUS_ENUM:
        errors.append(f"status must be one of {sorted(STATUS_ENUM)}, got {data['status']!r}")
    if data.get("status") != "success" and not data.get("status_reason"):
        errors.append("non-success status should include status_reason")
    for key, expected in (("result", dict), ("sources", dict), ("uncertainty", dict), ("change_record", list)):
        if key in data and not isinstance(data[key], expected):
            errors.append(f"{key} must be {expected.__name__}")

    if data.get("status") in {"success", "partial"}:
        result = data.get("result") if isinstance(data.get("result"), dict) else {}
        card = result.get("paper_card")
        if isinstance(card, dict):
            for key in CARD_KEYS:
                if not nonempty(card.get(key)):
                    warnings.append(f"paper_card.{key} is empty or missing")
        elif "chapter_notes" in result:
            # Chapter-aligned notes need the comparable paper-level card. Do not
            # force an irrelevant full card onto focused QA/translation/extraction tasks.
            warnings.append("result.paper_card is missing from chapter-aligned notes")
        if not data.get("evidence") and not collect_anchors(result):
            warnings.append("no anchors found; key conclusions should carry source evidence")

    required_fields, missing_fields = [], []
    if args.case:
        try:
            case = load_json(args.case)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read case JSON: {exc}", file=sys.stderr)
            return 1
        expected_id = case.get("case_id", case.get("id")) if isinstance(case, dict) else None
        if expected_id is not None and data.get("case_id") != expected_id:
            errors.append(f"case_id mismatch: result={data.get('case_id')!r}, input={expected_id!r}")
        required_fields = contract_fields(case)
        missing_fields = [field for field in required_fields if not field_present(data, field)]
        for field in missing_fields:
            errors.append(f"output_contract field missing: {field}")

    result_obj = data.get("result") if isinstance(data.get("result"), dict) else {}
    coverage = result_obj.get("coverage")
    if coverage is None:
        if "chapter_notes" in result_obj:
            warnings.append("chapter-aligned notes lack a section coverage list")
    elif not isinstance(coverage, dict):
        errors.append("result.coverage must be an object")
    else:
        for group, allowed, incomplete in (
            ("sections", {"covered", "not_present", "not_extracted"}, {"not_extracted"}),
            ("questions", {"answered", "not_reported", "uncertain"}, {"not_reported", "uncertain"}),
        ):
            entries = coverage.get(group, [])
            if not isinstance(entries, list):
                errors.append(f"result.coverage.{group} must be a list")
                continue
            for index, entry in enumerate(entries):
                if not isinstance(entry, dict) or entry.get("status") not in allowed:
                    errors.append(f"coverage.{group}[{index}] has missing/invalid status")
                elif entry.get("status") in incomplete and not nonempty(entry.get("reason")):
                    warnings.append(f"coverage.{group}[{index}] needs a reason for {entry.get('status')}")

    anchors = collect_anchors(data)
    anchor_stats = {"total": len(anchors), "page_verified": 0, "quote_verified": 0, "quote_failed": 0, "evidence_text_verified": 0, "evidence_text_failed": 0}
    if args.pages:
        try:
            source = load_json(args.pages)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read pages JSON: {exc}", file=sys.stderr)
            return 1
        page_map = {}
        if isinstance(source, dict) and isinstance(source.get("pages"), list):
            for page in source["pages"]:
                if isinstance(page, dict) and isinstance(page.get("page"), int) and isinstance(page.get("text"), str):
                    page_map[page["page"]] = page
        if not page_map:
            errors.append("pages JSON has no usable pages")
        for path, anchor, parent in anchors:
            numbers = page_numbers(anchor.get("page"))
            if not numbers:
                errors.append(f"{path}: missing or invalid PDF page")
                continue
            absent = [number for number in numbers if number not in page_map]
            if absent:
                errors.append(f"{path}: page(s) {absent} outside extracted page range")
                continue
            anchor_stats["page_verified"] += 1
            selected = [page_map[number] for number in numbers]
            target_text = "\n".join(page["text"] for page in selected)
            block_id = anchor.get("block_id")
            if block_id:
                blocks = [block for page in selected for block in page.get("blocks", []) if block.get("block_id") == block_id]
                if not blocks:
                    errors.append(f"{path}: block_id {block_id!r} not found on anchored page(s)")
                    continue
                target_text = "\n".join(block.get("text", "") for block in blocks)
            quote = anchor.get("quote")
            if nonempty(quote):
                if canonical(quote) in canonical(target_text):
                    anchor_stats["quote_verified"] += 1
                else:
                    anchor_stats["quote_failed"] += 1
                    errors.append(f"{path}: quote not found on anchored page/block")
            else:
                warnings.append(f"{path}: no short quote; page-only evidence is weaker")
            evidence_text = parent.get("evidence_text")
            if nonempty(evidence_text):
                if canonical(evidence_text) in canonical(target_text):
                    anchor_stats["evidence_text_verified"] += 1
                else:
                    anchor_stats["evidence_text_failed"] += 1
                    errors.append(f"{path}: evidence_text not found on anchored page/block")
            if parent.get("kind") == "reported" and not nonempty(quote) and not nonempty(evidence_text):
                warnings.append(f"{path}: reported claim has neither quote nor evidence_text")
            claim = parent.get("claim") or parent.get("value") or parent.get("a")
            if isinstance(claim, str):
                for number in NUMBER.findall(claim):
                    if number not in target_text:
                        warnings.append(f"{path}: claim number {number!r} not visible in anchored text")
    elif anchors:
        warnings.append("anchors were not source-checked; pass --pages paper-pages.json")

    report = {
        "result": str(Path(args.result).resolve()),
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "anchors": anchor_stats,
        "output_contract": {"required_fields": required_fields, "missing_fields": missing_fields},
    }
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    for problem in errors:
        print(f"error: {problem}", file=sys.stderr)
    if args.warn:
        for warning in warnings:
            print(f"warning: {warning}")
    print(json.dumps({
        "valid": not errors,
        "errors": len(errors),
        "warnings": len(warnings),
        "anchors": anchor_stats,
        "missing_contract_fields": missing_fields,
        "report": str(Path(args.report).resolve()) if args.report else None,
    }, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Extract a page-indexed, verifiable text layer from a research-paper PDF.

Usage:
    python prepare_paper.py PAPER.pdf --out-dir /app/work [--pdftotext pdftotext]

Outputs under --out-dir:
    paper-pages.json       Canonical page text plus deterministic block locators.
    paper-reading.txt      Same text with explicit PDF_PAGE markers.
    paper-layout.txt       Layout-preserving extraction for column/order review.
    outline-candidates.json Heuristic headings; every candidate needs agent review.

Only the Python standard library and the external pdftotext executable are used.
No paper content is inferred or repaired. A low-text/scanned PDF is reported as such.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

NAMED_HEADINGS = {
    "abstract", "introduction", "related work", "background", "methods", "method",
    "materials and methods", "methodology", "experiments", "experimental setup",
    "results", "results and discussion", "discussion", "conclusion", "conclusions",
    "limitations", "references", "acknowledgements", "acknowledgments", "appendix",
}
CN_HEADINGS = {
    "摘要", "引言", "绪论", "背景", "相关工作", "方法", "材料与方法", "实验",
    "实验设置", "结果", "结果与讨论", "讨论", "结论", "局限", "局限性", "参考文献", "附录",
}
NUMBERED_HEADING = re.compile(
    r"^\s*((?:\d+|[IVX]+)(?:\.\d+){0,3})[.)]?\s+([^\n]{1,160}?)\s*$"
)


def run_pdftotext(executable, pdf_path, layout):
    cmd = [executable, "-enc", "UTF-8"]
    if layout:
        cmd.append("-layout")
    cmd.extend([str(pdf_path), "-"])
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)


def split_pages(text):
    pages = text.replace("\r\n", "\n").replace("\r", "\n").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def split_blocks(text):
    """Blank-line blocks are mechanical locators, not claimed publisher IDs."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return [re.sub(r"\n{3,}", "\n\n", b).strip() for b in re.split(r"\n\s*\n", normalized) if b.strip()]


def heading_candidates(pages):
    candidates = []
    for page_number, page_text in enumerate(pages, 1):
        for line_number, raw_line in enumerate(page_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or len(line) > 180:
                continue
            match = NUMBERED_HEADING.match(line)
            if match and not line.endswith((".", "。", ";", "；")):
                candidates.append({
                    "page": page_number,
                    "line": line_number,
                    "section_id": match.group(1),
                    "title": match.group(2).strip(),
                    "raw": line,
                    "basis": "numbered-heading-pattern",
                    "needs_review": True,
                })
                continue
            bare = line.strip(" :：")
            if bare.lower() in NAMED_HEADINGS or bare in CN_HEADINGS:
                candidates.append({
                    "page": page_number,
                    "line": line_number,
                    "section_id": "",
                    "title": bare,
                    "raw": line,
                    "basis": "named-heading-pattern",
                    "needs_review": True,
                })
    return candidates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="Actual input PDF path")
    parser.add_argument("--out-dir", default="/app/work", help="Directory for derived files")
    parser.add_argument("--pdftotext", default="pdftotext", help="pdftotext executable")
    args = parser.parse_args(argv)

    pdf_path = Path(args.pdf).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if not pdf_path.is_file():
        print(f"error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1

    try:
        reading = run_pdftotext(args.pdftotext, pdf_path, layout=False)
    except FileNotFoundError:
        print(f"error: pdftotext executable not found: {args.pdftotext}", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print("error: pdftotext timed out after 180 seconds", file=sys.stderr)
        return 1
    if reading.returncode != 0:
        detail = reading.stderr.decode("utf-8", "replace").strip()
        print(f"error: pdftotext failed ({reading.returncode}): {detail}", file=sys.stderr)
        return 1

    reading_text = reading.stdout.decode("utf-8", "replace")
    pages = split_pages(reading_text)
    page_records = []
    for page_number, text in enumerate(pages, 1):
        blocks = split_blocks(text)
        page_records.append({
            "page": page_number,
            "char_count": len(re.sub(r"\s+", "", text)),
            "text": text,
            "blocks": [
                {"block_id": f"p{page_number:03d}-b{index:02d}", "text": block}
                for index, block in enumerate(blocks, 1)
            ],
        })

    total_chars = sum(record["char_count"] for record in page_records)
    warnings = []
    status = "ok"
    if not pages or total_chars < 100:
        status = "low_text"
        warnings.append("Little or no text layer; treat as a possible scan and use OCR, without guessing content.")
    if any(record["char_count"] < 20 for record in page_records):
        warnings.append("Some pages have almost no extracted text; inspect rendered pages for figures, formulas, or OCR needs.")

    source = {
        "source_pdf": str(pdf_path),
        "page_count": len(page_records),
        "page_numbering": "1-based PDF file page order; not a printed page label",
        "block_numbering": "Deterministic blank-line blocks generated by this script; not publisher paragraph IDs",
        "extraction": {"tool": "pdftotext", "mode": "reading", "status": status, "warnings": warnings},
        "pages": page_records,
    }
    (out_dir / "paper-pages.json").write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")

    marked = []
    for record in page_records:
        marked.append(f"===== PDF_PAGE {record['page']} =====\n{record['text'].strip()}\n")
    (out_dir / "paper-reading.txt").write_text("\n".join(marked), encoding="utf-8")

    layout = run_pdftotext(args.pdftotext, pdf_path, layout=True)
    if layout.returncode == 0:
        (out_dir / "paper-layout.txt").write_text(layout.stdout.decode("utf-8", "replace"), encoding="utf-8")
    else:
        warnings.append("Layout-preserving extraction failed; use the reading-order output and inspect rendered pages.")

    outline = {
        "source_pdf": str(pdf_path),
        "status": "heuristic_candidates_only",
        "instruction": "Review against the actual text before using as chapter_notes; never treat candidates as verified headings.",
        "candidates": heading_candidates(pages),
    }
    (out_dir / "outline-candidates.json").write_text(json.dumps(outline, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "status": status,
        "pdf": str(pdf_path),
        "pages": len(page_records),
        "non_whitespace_characters": total_chars,
        "outline_candidates": len(outline["candidates"]),
        "out_dir": str(out_dir),
        "warnings": warnings,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

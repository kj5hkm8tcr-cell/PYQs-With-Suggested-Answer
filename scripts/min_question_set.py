#!/usr/bin/env python3
"""Minimum question set books: the fewest questions that cover a chapter, with ICAI's solutions.

    python scripts/min_question_set.py <result.json> <out.pdf>

<result.json> lists, per unit, the selected questions in order (see the selection notes in the
file): past-paper questions are cut from ICAI's suggested answers exactly (question, then
ICAI's answer); RTP, MTP and study-material questions are copied as whole pages from ICAI's
PDF (question and solution pages as listed). Each question starts with a header naming its
source, marks, what it covers and what it adds over the questions before it.
"""

import json
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).parent))
from compose import Composer  # noqa: E402
from segment import segment  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def pyq_key(qid):
    """'PYQ 2026-09 Q4a' -> '4a'; 'PYQ 2025-01 Q5b.i' -> '5b.i'."""
    m = re.search(r"Q(\d+[a-z]?(?:-or)?(?:\.[ivx]+)?)\b", qid)
    return m.group(1) if m else None


def whole_pages(doc, pdf_path, pages):
    with pdfplumber.open(pdf_path) as pdf:
        heights = {i: float(pdf.pages[i - 1].height) for i in pages if 0 < i <= len(pdf.pages)}
    for i in pages:
        if i in heights:
            doc.region(pdf_path, i - 1, 30, heights[i] - 30)


def main():
    result = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    chapter = result["chapter"]
    total = sum(len(u["selected"]) for u in result["units"])
    doc = Composer(f"CA Foundation Accounting - {chapter} - Minimum Question Set")
    doc.cover([chapter, "CA Foundation  |  Paper 1 Accounting",
               "Minimum question set with ICAI solutions",
               f"{total} questions cover every adjustment ICAI has examined or practised"])
    segments, printed = {}, {}
    for unit in result["units"]:
        if not unit["selected"]:
            continue
        doc.heading(unit["unit"], outline_level=0, size=15)
        for q in unit["selected"]:
            if q["id"] in printed:  # a question selected for two units is printed once
                doc.heading(f"{q['order']}. {q['id']}", outline_level=1, size=12)
                doc.note(f"Same question as {printed[q['id']]}: solve it once. Here it also covers: "
                         + "; ".join(q.get("unique") or q.get("covers", [])), size=9.5)
                continue
            printed[q["id"]] = f"{unit['unit']}, No. {q['order']}"
            src = q["source_pdf"]
            if not Path(src).is_absolute():
                src = str(ROOT / src)
            marks = f"  ({q['marks']} marks)" if q.get("marks") else ""
            doc.heading(f"{q['order']}. {q['id']}{marks}", outline_level=1, size=12)
            if q.get("unique") and q["order"] > 1:
                doc.note("Adds: " + "; ".join(q["unique"]), size=9.5)
            else:
                doc.note("Covers: " + "; ".join(q.get("covers", [])), size=9.5)
            if q["id"].startswith("PYQ"):
                key = pyq_key(q["id"])
                if src not in segments:
                    segments[src] = segment(src)
                part = segments[src].get(key)
                if part and part.get("question") and part.get("answer"):
                    doc.label("QUESTION")
                    for region in part.get("stem", []) + part["question"]:
                        doc.region(src, *region)
                    doc.label("ICAI SUGGESTED ANSWER", highlight=True)
                    for region in part["answer"]:
                        doc.region(src, *region)
                    continue
            # every page needed: the question pages, then the solution pages
            ans_pdf = q.get("answer_source_pdf") or q.get("answer_pdf")
            pages = list(q.get("page_list") or q["pages"])
            if not ans_pdf:
                pages += [x for x in q.get("answer_pages", []) if x not in pages]
            doc.label("ICAI QUESTION AND SOLUTION")
            whole_pages(doc, src, pages)
            if ans_pdf:  # answers printed in a separate ICAI file
                ans = ans_pdf if Path(ans_pdf).is_absolute() else str(ROOT / ans_pdf)
                doc.label("ICAI SOLUTION", highlight=True)
                whole_pages(doc, ans, q.get("answer_pages_in_answer_pdf") or q.get("answer_pages", []))
    doc.save(out)
    print(f"wrote {out} ({total} questions)")


if __name__ == "__main__":
    main()

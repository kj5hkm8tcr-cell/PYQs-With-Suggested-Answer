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


def markers(qid):
    """Line patterns where this question starts and where the next one starts."""
    m = re.search(r"Illustration\s+(\d+)", qid)
    if m:
        n = int(m.group(1))
        return rf"^\s*Illustration\s+{n}\b", rf"^\s*(Illustration\s+{n + 1}\b|Illustration\s+\d+|SUMMARY|TEST YOUR KNOWLEDGE)"
    m = re.search(r"(?:TYK|Practical)[^Q]*Q\s*(\d+)|\bQ(\d+)", qid)
    if m:
        n = int(m.group(1) or m.group(2))
        return rf"^\s*(Question\s+)?{n}\s*[.)]?\s", rf"^\s*(Question\s+)?{n + 1}\s*[.)]?\s"
    return None, None


def runs(pages):
    """[3, 4, 9, 10] -> [[3, 4], [9, 10]]: the question, then its solution printed elsewhere."""
    out = []
    for p in pages:
        if out and p == out[-1][-1] + 1:
            out[-1].append(p)
        else:
            out.append([p])
    return out


def whole_pages(doc, pdf_path, pages, qid=""):
    """Copy the pages, cropped to this question: from its number to the next question's number
    (searched on the first and last page of each run of pages); whole pages when not found."""
    start, end = markers(qid)
    with pdfplumber.open(pdf_path) as pdf:
        for run in runs([i for i in pages if 0 < i <= len(pdf.pages)]):
            for k, i in enumerate(run):
                page = pdf.pages[i - 1]
                height = float(page.height)
                top, bottom = 30.0, height - 30
                lines = sorted(page.extract_text_lines(), key=lambda l: l["top"]) if start else []
                if k == 0 and start:
                    hit = next((l for l in lines if re.match(start, l["text"])), None)
                    if hit:
                        top = max(0.0, hit["top"] - 6)
                if k == len(run) - 1 and end:
                    nxt = next((l for l in lines if l["top"] > top + 8 and re.match(end, l["text"])), None)
                    if nxt:
                        bottom = nxt["top"] - 4
                if bottom - top > 10:
                    doc.region(pdf_path, i - 1, top, bottom)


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
            whole_pages(doc, src, pages, q["id"])
            if ans_pdf:  # answers printed in a separate ICAI file
                ans = ans_pdf if Path(ans_pdf).is_absolute() else str(ROOT / ans_pdf)
                doc.label("ICAI SOLUTION", highlight=True)
                whole_pages(doc, ans, q.get("answer_pages_in_answer_pdf") or q.get("answer_pages", []), q["id"])
    doc.save(out)
    print(f"wrote {out} ({total} questions)")


if __name__ == "__main__":
    main()

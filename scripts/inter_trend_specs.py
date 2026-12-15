#!/usr/bin/env python3
"""Specs for the question-wise trend deck and table of Inter Cost (Paper 4) and FM (Paper 6, Section A).

    python scripts/inter_trend_specs.py <out dir>

Reads the topic labels in analysis/trend-labels/labels-<paper>.json (one short label per question
part and MCQ group, written from the question text), and takes each part's chapter and marks the
way chapter_weightage.py does. Writes <out dir>/cost.json and <out dir>/fm.json for
accounts_trend_deck.py and attempt_table_pdf.py.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import chapter_weightage as cw  # noqa: E402
from build_pyq import CACHE, fetch, sources  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SHORT_ATTEMPT = {"2026-09": "Sep'26", "2026-05": "May'26", "2026-01": "Jan'26", "2025-09": "Sep'25",
                 "2025-05": "May'25", "2025-01": "Jan'25", "2024-09": "Sep'24", "2024-05": "May'24"}
FIRST = "2024-05"  # new syllabus


def fmt(m):
    return f"{round(m, 1):g}"


def part_data(stem):
    """{attempt: {key: (chapter keys, marks)}} for the paper, newest attempt first."""
    spec = json.loads((ROOT / "data" / "intermediate" / f"{stem}.json").read_text())
    cs_file = ROOT / "analysis" / "cs-chapters" / f"intermediate-{stem}.json"
    cs = json.loads(cs_file.read_text()) if cs_file.exists() else {}
    qp_file = ROOT / "analysis" / "question-papers" / f"intermediate-{stem}.json"
    qp = json.loads(qp_file.read_text()) if qp_file.exists() else {}
    for at, add in cw.ADDITIONS.get(f"intermediate/{stem}", {}).items():
        qp.setdefault(at, {}).setdefault("map", {}).update(add["map"])
        qp[at].setdefault("marks", {}).update(add["marks"])
    out = {}
    for a in sorted(spec["attempts"], key=lambda a: a["attempt"], reverse=True):
        at = a["attempt"]
        if at < FIRST:
            continue
        s = sources(a)[0]
        texts = cw.question_texts(fetch(s["url"], CACHE / spec["level"] / spec["paper"] / Path(s["url"]).name))
        extra = qp.get(at, {})
        mapping = dict(s["map"])
        for k, ch in extra.get("map", {}).items():
            if k not in mapping and (k.startswith("m") or k in extra.get("marks", {})):
                mapping[k] = ch
        mk = cw.part_marks(texts, mapping, spec["level"])
        mk.update({k: float(v) for k, v in extra.get("marks", {}).items() if k in mapping})
        mk = cw.fit_to_structure(mk, f"intermediate/{stem}", texts, rescale=False)  # show marks as printed
        rows = {}
        for k, ch in mapping.items():
            if ch == "CS":
                ch = cs.get(at, {}).get(k)
            rows[k] = ([str(c) for c in (ch if isinstance(ch, list) else [ch])], mk.get(k, 0))
        out[at] = rows
    return spec, out


def row_label(key):
    q, letter = re.match(r"(\d+)([a-z]?)", key).groups()
    return f"{q}({letter})" if letter else q


def build(stem, labels, questions, mcq_filter, title, eyebrow, weight_chapters, short, or_keys=None):
    spec, data = part_data(stem)
    names = {str(k): (v if isinstance(v, str) else v["name"]) for k, v in spec["chapters"].items()}
    attempts = list(data)
    or_keys = or_keys or {}
    rows = {}      # row label -> {attempt: (text, marks)}
    chapters = {}  # row label -> Counter of chapter names
    for at in attempts:
        lab = labels[at]["parts"]
        by_row = {}
        for k, (chs, m) in data[at].items():
            if k.startswith("m"):
                continue
            q = int(re.match(r"\d+", k).group())
            if q not in questions:
                continue
            base = k.split(".")[0]
            alt = base.endswith("-or") or k in or_keys.get(at, ())
            row = row_label(or_keys.get(at, {}).get(k, base.replace("-or", "")))
            text = lab.get(k) or lab.get(base) or lab.get(base.replace("-or", "")) or ""
            entry = by_row.setdefault(row, {"texts": [], "alts": [], "marks": 0.0, "ch": Counter()})
            if alt:
                if text and text not in entry["alts"]:
                    entry["alts"].append(text)
                continue
            if text and text not in entry["texts"]:
                entry["texts"].append(text)
            entry["marks"] += m
            for c in chs:
                entry["ch"][names.get(c, c)] += 1
        for row, en in by_row.items():
            txt = " + ".join(en["texts"])
            if en["alts"]:
                txt += " or " + " or ".join(en["alts"])
            rows.setdefault(row, {})[at] = (f"{txt} ({fmt(en['marks'])})", en["marks"])
            chapters.setdefault(row, Counter()).update(en["ch"].keys())
    # MCQs: one row per block of numbers (1-5, 6-10, 11-15, ...), a cell lists the groups in it
    mcq_rows, mcq_nums = {}, {}
    for at in attempts:
        groups = labels[at].get("mcq_groups", [])
        for g in groups:
            keys = [k for k in g["keys"] if k in data[at]]
            if not keys or not mcq_filter(data[at][keys[0]][0]):
                continue
            first = int(keys[0][1:])
            block = (first - 1) // 5
            marks = sum(data[at][k][1] for k in keys)
            lab = f"{g['label']} ({len(keys)} MCQs)" if len(keys) > 1 else g["label"]
            mcq_rows.setdefault(block, {}).setdefault(at, []).append((lab, marks))
            nums = mcq_nums.setdefault(block, set())
            nums.update(int(k[1:]) for k in keys)
    parts = {}
    for row in sorted(rows, key=lambda r: (int(re.match(r"\d+", r).group()), r)):
        by = rows[row]
        marks = sorted({fmt(by[a][1]) for a in by}, key=float, reverse=True)
        parts[row] = {"marks": "/".join(marks), "cells": [by[a][0] if a in by else "–" for a in attempts]}
    for block in sorted(mcq_rows):
        by = mcq_rows[block]
        lo, hi = min(mcq_nums[block]), max(mcq_nums[block])
        cells = []
        for a in attempts:
            if a in by:
                cells.append("; ".join(t for t, _ in by[a]))
            elif a == "2024-05":
                cells.append("MCQs not published by ICAI")
            else:
                cells.append("–")
        totals = sorted({fmt(sum(m for _, m in by[a])) for a in by}, key=float, reverse=True)
        parts[f"MCQ {lo}–{hi}"] = {"marks": "/".join(totals), "cells": cells}
    notes = {}
    for q in questions:
        bits = []
        for row in [r for r in rows if int(re.match(r"\d+", r).group()) == q]:
            top, n = chapters[row].most_common(1)[0]
            bits.append(f"{row} {short.get(top, top)} ({n}/{len(rows[row])})")
        notes[str(q)] = "Most often: " + " · ".join(bits)
    notes["MCQ"] = notes["MCQ2"] = "Part I: 2 marks each. May 2024 MCQs were never published by ICAI."
    latest = attempts[0]
    return {
        "name": title, "title": title.replace(" - ", " – "), "eyebrow": eyebrow,
        "attempts": [SHORT_ATTEMPT[a] for a in attempts],
        "period": "May 2024 to September 2026", "latest": "September 2026",
        "questions": [str(q) for q in questions] + [g for g in ("MCQ", "MCQ2") if any(
            k.split(" ")[0] == "MCQ" and (int(re.search(r"\d+", k).group()) > 10) == (g == "MCQ2") for k in parts)],
        "question_notes": notes, "strategy": [],
        "weight_paper": spec["paper"], "weight_chapters": weight_chapters, "short": short,
        "parts": parts,
        "footnote": "Marks in brackets. MCQs are 2 marks each; May 2024 MCQs were not published by ICAI. "
                    "“or” = an alternative (OR) question.",
        "_latest_attempt": latest,
    }


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    lab_dir = ROOT / "analysis" / "trend-labels"
    cost = json.loads((lab_dir / "labels-paper-4-cost-and-management-accounting.json").read_text())
    fm = json.loads((lab_dir / "labels-paper-6-fm-and-sm.json").read_text())
    cost_short = {"Introduction to Cost and Management Accounting": "Intro to Cost & Mgmt Accounting",
                  "Employee Cost and Direct Expenses": "Employee Cost",
                  "Overheads – Absorption Costing Method": "Overheads",
                  "Process & Operation Costing": "Process Costing",
                  "Joint Products and By Products": "Joint & By-products",
                  "Budgets and Budgetary Control": "Budgets"}
    spec = build("paper-4-cost-and-management-accounting", cost, range(1, 7), lambda chs: True,
                 "CA Inter Cost - Last 8 Attempt Analysis", "CA Intermediate · Paper 4 Cost and Management Accounting",
                 None, cost_short,
                 or_keys={"2024-05": {"6d": "6c"}})
    (out / "cost.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))
    fm_short = {"Scope and Objectives of Financial Management": "Scope & Objectives of FM",
                "Financial Analysis and Planning – Ratio Analysis": "Ratio Analysis",
                "Financing Decisions – Capital Structure": "Capital Structure",
                "Financing Decisions – Leverages": "Leverages", "Investment Decisions": "Capital Budgeting",
                "Management of Working Capital": "Working Capital"}
    spec = build("paper-6-fm-and-sm", fm, range(1, 5), lambda chs: any(c.startswith("A-") for c in chs),
                 "CA Inter FM - Last 8 Attempt Analysis", "CA Intermediate · Paper 6A Financial Management",
                 [f"A-{i}" for i in range(1, 10)], fm_short,
                 or_keys={"2024-09": {"4d": "4c"}})
    (out / "fm.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))
    print("wrote", out / "cost.json", out / "fm.json")


if __name__ == "__main__":
    main()

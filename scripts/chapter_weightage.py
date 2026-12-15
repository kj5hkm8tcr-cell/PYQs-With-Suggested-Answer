#!/usr/bin/env python3
"""Chapter-wise marks of every Foundation and Intermediate paper from May 2024 onwards.

    python scripts/chapter_weightage.py [first attempt, default 2024-05]

Marks of each question part are read from the "(n Marks)" printed in ICAI's suggested
answers. MCQs carry their printed marks (Foundation 1, Intermediate 2 when not printed).
A part filed under two chapters splits its marks equally; case-scenario MCQs use their own
chapter from analysis/cs-chapters; OR alternatives and out-of-syllabus ("X") parts are
left out. Optional questions are counted: these are the marks ICAI set, not the 100 a
student answers.

Writes analysis/chapter-weightage.json and analysis/chapter-weightage.csv.
"""

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_pyq import CACHE, attempt_name, fetch, sources  # noqa: E402
from segment import segment, text_of  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADDITIONS = json.loads((ROOT / "analysis" / "map-additions.json").read_text())
SPLIT = re.compile(r"(\d+(?:\.\d+)?(?:\s*\+\s*\d+(?:\.\d+)?)+)\s*=\s*(\d+(?:\.\d+)?)\s*Marks?", re.I)
MARKS = re.compile(r"(\d+(?:\.\d+)?)\s*Marks?\s*[)\]]", re.I)  # "(5 Marks)", "(2 + 3 = 5 Marks)", "(6 x 2 = 12 Marks)"


def question_texts(src):
    """Each part's question text, kept next to the cached PDF (segmenting is slow)."""
    saved = Path(str(src) + ".questions.json")
    if saved.exists():
        return json.loads(saved.read_text())
    texts = text_of(str(src), segment(str(src)), 100000)
    saved.write_text(json.dumps(texts))
    return texts


def part_marks(texts, mapping, level):
    """{key: marks} for the keys of a map (parts, items, MCQs)."""
    out = {}
    for key in mapping:
        if key.startswith("m"):
            found = MARKS.findall(texts.get(key, ""))
            out[key] = float(found[-1]) if found else (1.0 if level == "CA Foundation" else 2.0)
            continue
        found = MARKS.findall(texts.get(key, ""))
        out[key] = sum(map(float, found))
    # items whose marks are printed once for the whole part ("(6 x 2 = 12 Marks)" after the
    # last item): share the part's marks equally
    groups = {}
    for key in mapping:
        if "." in key:
            groups.setdefault(key.split(".")[0], []).append(key)
    for part, items in groups.items():
        found = [k for k in items if out[k]]
        total = sum(map(float, MARKS.findall(texts.get(part, "")))) or \
            (out[found[0]] if len(found) == 1 and len(items) > 1 else 0)
        if total and len(found) <= 1:
            for k in items:
                out[k] = total / len(items)
    return out


# Marks of each question, as ICAI sets every paper (question number -> marks)
STRUCTURE = {
    "foundation/paper-1-accounting": 20, "foundation/paper-2-business-laws": 20,
    "intermediate/paper-1-advanced-accounting": 14, "intermediate/paper-2-corporate-and-other-laws": 14,
    "intermediate/paper-4-cost-and-management-accounting": 14, "intermediate/paper-5-auditing-and-ethics": 14,
    "intermediate/paper-3-taxation": {"1": 15, "2": 10, "3": 10, "4": 10, "5": 15, "6": 10, "7": 10, "8": 10},
    "intermediate/paper-6-fm-and-sm": {"1": 15, "2": 10, "3": 10, "4": 10, "5": 15, "6": 10, "7": 10, "8": 15},
}


def fit_to_structure(marks, paper_id, texts=None, rescale=True):
    """Make each descriptive question add up to its set marks: a part with no printed marks
    takes the remainder; text that double-counts (an OR printed inside a part) is scaled down."""
    struct = STRUCTURE.get(paper_id)
    if not struct:
        return marks
    by_q = {}
    for key in marks:
        if not key.startswith("m") and "-or" not in key:
            by_q.setdefault(re.match(r"\d+", key).group(), []).append(key)
    for q, keys in by_q.items():
        # "(4+5+5=14 Marks)" printed after the last part gives every part's marks in order
        parts = [k for k in keys if "." not in k]
        if len(parts) > 1 and len(parts) == len(keys) and texts is not None:
            m = SPLIT.findall(texts.get(parts[-1], ""))
            if m:
                addends = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m[-1][0])]
                if len(addends) == len(parts) and sum(marks[k] > 0 for k in parts[:-1]) == 0:
                    for k, v in zip(parts, addends):
                        marks[k] = v
        target = struct if isinstance(struct, (int, float)) else struct.get(q)
        if not target:
            continue
        known = sum(marks[k] for k in keys)
        empty = [k for k in keys if not marks[k]]
        if empty and known < target:
            for k in empty:
                marks[k] = (target - known) / len(empty)
        elif rescale and known and abs(known - target) > 0.01 and not empty:
            for k in keys:
                marks[k] *= target / known
    return marks


def main():
    first = sys.argv[1] if len(sys.argv) > 1 else "2024-05"
    papers, rows = [], []
    for level_dir in ("foundation", "intermediate"):
        for paper_file in sorted((ROOT / "data" / level_dir).glob("*.json")):
            spec = json.loads(paper_file.read_text())
            names = {str(k): (v if isinstance(v, str) else v["name"]) for k, v in spec["chapters"].items()}
            cs_file = ROOT / "analysis" / "cs-chapters" / f"{level_dir}-{paper_file.stem}.json"
            cs = json.loads(cs_file.read_text()) if cs_file.exists() else {}
            # question-paper extras: marks where the suggested answers print none, and MCQs the
            # suggested answers left out (Inter May 2024)
            qp_file = ROOT / "analysis" / "question-papers" / f"{level_dir}-{paper_file.stem}.json"
            qp = json.loads(qp_file.read_text()) if qp_file.exists() else {}
            for at, add in ADDITIONS.get(f"{level_dir}/{paper_file.stem}", {}).items():
                qp.setdefault(at, {}).setdefault("map", {}).update(add["map"])
                qp[at].setdefault("marks", {}).update(add["marks"])
            attempts = sorted((a for a in spec["attempts"] if a["attempt"] >= first), key=lambda a: a["attempt"])
            table = {c: {} for c in names}
            totals, missing = {}, []
            for a in attempts:
                at = a["attempt"]
                for s in sources(a):
                    src = fetch(s["url"], CACHE / spec["level"] / spec["paper"] / Path(s["url"]).name)
                    texts = question_texts(src)
                    extra = qp.get(at, {})
                    mapping = dict(s["map"])
                    for key, ch in extra.get("map", {}).items():
                        if key not in mapping and (key.startswith("m") or key in extra.get("marks", {})):
                            mapping[key] = ch
                    mk = part_marks(texts, mapping, spec["level"])
                    mk.update({k: float(v) for k, v in extra.get("marks", {}).items() if k in mapping})
                    mk = fit_to_structure(mk, f"{level_dir}/{paper_file.stem}", texts)
                    for key, ch in mapping.items():
                        if key.split(".")[0].endswith("-or"):
                            continue
                        if not mk.get(key):
                            missing.append(f"{at} {key}")
                            continue
                        if ch == "CS":
                            ch = cs.get(at, {}).get(key)
                        chs = [str(c) for c in (ch if isinstance(ch, list) else [ch]) if str(c) in names]
                        for c in chs:
                            table[c][at] = table[c].get(at, 0) + mk[key] / len(chs)
                        if chs:
                            totals[at] = totals.get(at, 0) + mk[key]
            for c, by in table.items():
                for at, m in by.items():
                    rows.append([spec["level"], spec["paper"], c, names[c], at, attempt_name(at), round(m, 2)])
            papers.append({"level": spec["level"], "paper": spec["paper"], "chapters": names,
                           "attempts": [a["attempt"] for a in attempts], "marks": table,
                           "totals": totals, "missing_marks": missing})
            print(f"{spec['level']:16} {spec['paper'][:38]:38} " +
                  " ".join(f"{at}:{totals.get(at, 0):.0f}" for at in [a['attempt'] for a in attempts]) +
                  (f"  MISSING {missing}" if missing else ""))
    (ROOT / "analysis" / "chapter-weightage.json").write_text(json.dumps(papers, indent=1))
    with open(ROOT / "analysis" / "chapter-weightage.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "paper", "chapter_key", "chapter", "attempt", "attempt_name", "marks"])
        w.writerows(rows)


if __name__ == "__main__":
    main()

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
    # items whose marks are printed once for the whole part: share the part's marks
    for key in mapping:
        if "." in key and not out[key]:
            part = key.split(".")[0]
            siblings = [k for k in mapping if k.split(".")[0] == part]
            total = sum(map(float, MARKS.findall(texts.get(part, ""))))
            if total:
                for k in siblings:
                    if not out[k]:
                        out[k] = total / len(siblings) if all(not out[s] for s in siblings) \
                            else max(0.0, total - sum(out[s] for s in siblings)) / sum(1 for s in siblings if not out[s])
    return out


def main():
    first = sys.argv[1] if len(sys.argv) > 1 else "2024-05"
    papers, rows = [], []
    for level_dir in ("foundation", "intermediate"):
        for paper_file in sorted((ROOT / "data" / level_dir).glob("*.json")):
            spec = json.loads(paper_file.read_text())
            names = {str(k): (v if isinstance(v, str) else v["name"]) for k, v in spec["chapters"].items()}
            cs_file = ROOT / "analysis" / "cs-chapters" / f"{level_dir}-{paper_file.stem}.json"
            cs = json.loads(cs_file.read_text()) if cs_file.exists() else {}
            attempts = sorted((a for a in spec["attempts"] if a["attempt"] >= first), key=lambda a: a["attempt"])
            table = {c: {} for c in names}
            totals, missing = {}, []
            for a in attempts:
                at = a["attempt"]
                for s in sources(a):
                    src = fetch(s["url"], CACHE / spec["level"] / spec["paper"] / Path(s["url"]).name)
                    texts = question_texts(src)
                    mk = part_marks(texts, s["map"], spec["level"])
                    for key, ch in s["map"].items():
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

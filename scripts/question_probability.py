#!/usr/bin/env python3
"""Which chapter comes in which question: chances from the last 8 attempts (Inter Cost and FM).

    python scripts/question_probability.py <out dir>

For every question part (1(a), 1(b) ...) and every question (Q1 ...) of the practical questions
(Cost Q1-Q5, FM Q1-Q3; the theory question is left out), counts in how many attempts each chapter
came there. "Chance" = that count out of the attempts (8, May 2024 to Sep 2026). OR alternatives
are left out. Writes, per paper, an interactive page (same toolbar as the trend decks) and PDFs
of it in dark and light.
"""

import html
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from inter_trend_specs import part_data  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
e = html.escape

PAPERS = [
    {"stem": "paper-4-cost-and-management-accounting", "file": "CA Inter Cost", "questions": [1, 2, 3, 4, 5],
     "title": "CA Intermediate · Paper 4 Cost and Management Accounting", "theory": "Q6 (theory) left out.",
     "skip": {("2024-05", "6d")},
     "short": {"Introduction to Cost and Management Accounting": "Intro to Cost & Mgmt Accounting",
               "Employee Cost and Direct Expenses": "Employee Cost", "Overheads – Absorption Costing Method": "Overheads",
               "Process & Operation Costing": "Process Costing", "Joint Products and By Products": "Joint & By-products",
               "Budgets and Budgetary Control": "Budgets"}},
    {"stem": "paper-6-fm-and-sm", "file": "CA Inter FM", "questions": [1, 2, 3],
     "title": "CA Intermediate · Paper 6A Financial Management", "theory": "Q4 (theory) and Strategic Management left out.",
     "skip": {("2024-09", "4d")},
     "short": {"Scope and Objectives of Financial Management": "Scope & Objectives of FM",
               "Financial Analysis and Planning – Ratio Analysis": "Ratio Analysis",
               "Financing Decisions – Capital Structure": "Capital Structure", "Financing Decisions – Leverages": "Leverages",
               "Investment Decisions": "Capital Budgeting", "Management of Working Capital": "Working Capital"}},
]


def counts(p):
    spec, data = part_data(p["stem"])
    names = {str(k): (v if isinstance(v, str) else v["name"]) for k, v in spec["chapters"].items()}
    part = defaultdict(lambda: defaultdict(set))
    part_seen = defaultdict(set)
    question = defaultdict(lambda: defaultdict(set))
    for at, rows in data.items():
        for k, (chs, _) in rows.items():
            base = k.split(".")[0]
            if k.startswith("m") or base.endswith("-or") or (at, k) in p["skip"]:
                continue
            q, letter = re.match(r"(\d+)([a-z]?)", base).groups()
            if int(q) not in p["questions"]:
                continue
            row = f"{q}({letter})" if letter else q
            part_seen[row].add(at)
            for c in chs:
                n = p["short"].get(names.get(c, c), names.get(c, c))
                part[row][n].add(at)
                question[q][n].add(at)
    order = lambda r: (int(re.match(r"\d+", r).group()), r)
    parts = {r: {"n": len(part_seen[r]), "chapters": sorted(((c, len(a)) for c, a in part[r].items()), key=lambda x: (-x[1], x[0]))}
             for r in sorted(part, key=order)}
    questions = {q: sorted(((c, len(a)) for c, a in question[q].items()), key=lambda x: (-x[1], x[0])) for q in sorted(question, key=int)}
    return len(data), parts, questions


def pct(k, n):
    return f"{round(100 * k / n)}%"


def page(p):
    n, parts, questions = counts(p)
    secs = []
    secs.append(f'<section class="title"><p class="eyebrow">{e(p["title"])}</p><h1>Which chapter comes in which question?</h1>'
                f'<p class="sub">Chances from the last {n} attempts, May 2024 to September 2026</p>'
                f'<p class="src">“3/8” = that chapter came in that question in 3 of the {n} attempts (38%). {e(p["theory"])} '
                f'OR alternatives not counted. Past frequency, not a guarantee.</p></section>')
    rows = "".join(
        f'<tr><th>Q{q}</th><td>' + " · ".join(f'<b>{e(c)}</b> {k}/{n} <small>({pct(k, n)})</small>' for c, k in ch[:4]) + "</td></tr>"
        for q, ch in questions.items())
    secs.append(f'<section><h2>At a glance: most likely chapters in each question</h2>'
                f'<table><tr><th>Question</th><th>Most likely chapters (attempts out of {n})</th></tr>{rows}</table>'
                f'<p class="note">Start with the question whose likely chapters are your strongest.</p></section>')
    for q, ch in questions.items():
        bars = "".join(f'<div class="w"><span>{e(c)}</span><i style="width:{100 * k / n:.0f}%"></i><b>{k}/{n} · {pct(k, n)}</b></div>'
                       for c, k in ch)
        cards = ""
        for r, v in parts.items():
            if re.match(r"\d+", r).group() != q:
                continue
            items = "".join(f"<li><span>{e(c)}</span><b>{k}/{v['n']} · {pct(k, v['n'])}</b></li>" for c, k in v["chapters"])
            seen = "" if v["n"] == n else f' <small>(asked in {v["n"]} of {n})</small>'
            cards += f'<div class="card"><h3>{r}{seen}</h3><ul>{items}</ul></div>'
        secs.append(f'<section><h2>Question {q}: chance of each chapter</h2><div class="split">'
                    f'<div class="col"><h3>Whole question (any part)</h3>{bars}</div><div class="cards">{cards}</div></div></section>')
    # chapter finder: for each chapter, its chance in every question
    chapters = sorted({c for ch in questions.values() for c, _ in ch})
    best = {c: max(k for ch in questions.values() for cc, k in ch if cc == c) for c in chapters}
    chapters.sort(key=lambda c: (-best[c], c))
    head = "".join(f"<th>Q{q}</th>" for q in questions)
    body = ""
    for c in chapters:
        cells = ""
        for q, ch in questions.items():
            k = dict(ch).get(c, 0)
            where = [r for r, v in parts.items() if re.match(r"\d+", r).group() == q and dict(v["chapters"]).get(c)]
            hot = " class=hot" if k >= 3 else (" class=warm" if k == 2 else "")
            cells += (f"<td{hot}>{k}/{n} <small>· {', '.join(where)}</small></td>" if k else "<td class=zero>–</td>")
        body += f"<tr><th>{e(c)}</th>{cells}</tr>"
    secs.append(f'<section><h2>Chapter finder: where does my strong chapter come?</h2>'
                f'<table class="finder"><tr><th>Chapter</th>{head}</tr>{body}</table>'
                f'<p class="note">Darker = came in 3 or more of {n} attempts. Small print = the parts it came in.</p></section>')
    return secs


EXTRA_CSS = """
.split { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr); gap: 2.5vw; align-items: start; }
.col { display: flex; flex-direction: column; gap: .5em; }
.col h3, .card h3 { margin: 0 0 .3em; font-size: 1.05em; color: var(--accent); }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(14em, 1fr)); gap: 1em; }
.card { border: 2px solid var(--rule); border-radius: .5em; padding: .6em .8em; background: var(--band); }
.card ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: .25em; }
.card li { display: flex; justify-content: space-between; gap: .8em; }
.card li b { white-space: nowrap; }
.w { grid-template-columns: minmax(8em, 42%) 1fr 6.5em; }
table.finder td { text-align: center; white-space: nowrap; }
table.finder td.hot { background: var(--new) !important; color: var(--new-fg); font-weight: bold; }
table.finder td.warm { font-weight: bold; }
table.finder td.zero { color: var(--muted); }
@media print {
  @page { size: 13.333in 7.5in; margin: 0; }
  body { overflow: visible; font-size: 21px; }
  table.finder { font-size: .78em; }
  table.finder th, table.finder td { padding: .22em .4em; }
  .card { padding: .4em .6em; } .cards { gap: .6em; }
  .bar { display: none; }
  section { display: flex !important; position: relative; inset: auto; height: 7.5in; overflow: hidden; break-after: page; }
}
"""


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    template = (Path(__file__).with_name("accounts_trend_deck.html").read_text()
                .replace("</style>", EXTRA_CSS + "</style>"))
    for p in PAPERS:
        name = f"{p['file']} - Question-wise Chapter Chances"
        html_path = out / f"{name} (Interactive).html"
        html_path.write_text(template.replace("<title>Accounts Attempt Trend</title>", f"<title>{e(p['file'])} Chapter Chances</title>")
                             .replace("<!--SLIDES-->", "\n".join(page(p))))
        for theme in ("dark", "light"):
            pdf = out / f"{name} ({theme.title()}).pdf"
            js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
                  "const pg=await b.newPage({viewport:{width:1280,height:720}});"
                  f"await pg.addInitScript(()=>{{try{{localStorage.setItem('bg','{theme}');localStorage.setItem('scale','1')}}catch(e){{}}}});"
                  f"await pg.goto('file://{html_path.resolve()}');await pg.emulateMedia({{media:'print'}});"
                  f"await pg.pdf({{path:{json.dumps(str(pdf.resolve()))},preferCSSPageSize:true,printBackground:true}});await b.close();}})();")
            subprocess.run(["node", "-e", js], check=True)
        print("wrote", name)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""One-page-per-subject PDF of chapter-wise weightage (run chapter_weightage.py first).

    python scripts/weightage_pdf.py <out.pdf>

Writes an HTML file next to the PDF and prints it to PDF with headless Chromium (Playwright).
"""

import html
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_pyq import attempt_name  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
e = html.escape

NOTES = {
    "Paper 3 - Quantitative Aptitude": "ICAI published Paper 3 only from May 2025, so earlier attempts are blank.",
    "Paper 4 - Business Economics": "ICAI published Paper 4 only from May 2025, so earlier attempts are blank.",
}


def fmt(x):
    return f"{round(x, 1):g}"


def short(a):
    n = attempt_name(a)
    return n.replace("January", "Jan").replace("September", "Sep").replace("December", "Dec")


def page(p, level_attempts):
    attempts = level_attempts
    marks, names, totals = p["marks"], p["chapters"], p["totals"]
    have = [a for a in attempts if a in totals]
    grand = sum(totals[a] for a in have)
    rows = []
    peak = max((m for by in marks.values() for m in by.values()), default=1)
    for key, name in names.items():
        by = marks.get(key, {})
        tot = sum(by.get(a, 0) for a in have)
        cells = []
        for a in attempts:
            if a not in totals:
                cells.append('<td class="n na">–</td>')
                continue
            m = by.get(a, 0)
            shade = 0.08 + 0.55 * (m / peak) if m else 0
            cells.append(f'<td class="n" style="background:rgba(31,94,140,{shade:.2f})">{fmt(m)}</td>' if m
                         else '<td class="n zero">0</td>')
        share = 100 * tot / grand if grand else 0
        avg = tot / len(have) if have else 0
        rows.append(f'<tr><td class="ch"><span class="k">{e(key)}</span> {e(name)}</td>{"".join(cells)}'
                    f'<td class="n b">{fmt(tot)}</td><td class="n">{avg:.1f}</td>'
                    f'<td class="n b">{share:.1f}%<div class="bar"><i style="width:{min(100, share * 2.5):.0f}%"></i></div></td></tr>')
    head = "".join(f'<th class="n">{short(a)}</th>' for a in attempts)
    tot_cells = "".join(f'<td class="n b">{fmt(totals[a])}</td>' if a in totals else '<td class="n na">–</td>' for a in attempts)
    top = sorted(names, key=lambda k: -sum(marks.get(k, {}).get(a, 0) for a in have))[:3]
    top_txt = ", ".join(f"{names[k]} ({100 * sum(marks.get(k, {}).get(a, 0) for a in have) / grand:.0f}%)" for k in top)
    note = NOTES.get(p["paper"], "")
    if p["level"] == "CA Intermediate" and "2024-05" in p["totals"]:
        note += (" May 2024 counts written questions only: ICAI did not publish that attempt's MCQ booklet (Part I),"
                 " so its column totals 30 marks less.")
    return f'''<section>
<div class="eyebrow">{e(p["level"])} · Chapter-wise weightage · {short(have[0])} to {short(have[-1])}</div>
<h1>{e(p["paper"])}</h1>
<p class="lede">Marks asked from each chapter in every attempt. Heaviest: {e(top_txt)}.</p>
<table><thead><tr><th>Chapter</th>{head}<th class="n">Total</th><th class="n">Avg / attempt</th><th class="n">Weightage</th></tr></thead>
<tbody>{"".join(rows)}</tbody>
<tfoot><tr><td class="ch b">Marks set in the paper</td>{tot_cells}<td class="n b">{fmt(grand)}</td><td class="n">{grand / len(have):.1f}</td><td class="n b">100%</td></tr></tfoot></table>
<p class="foot">Marks include MCQs and written questions together, and every question set (also the optional ones), so a paper totals more than 100. An OR alternative is not counted. A question on two chapters is split equally. {e(note)}</p>
</section>'''


def main():
    out = Path(sys.argv[1])
    papers = json.loads((ROOT / "analysis" / "chapter-weightage.json").read_text())
    level_attempts = {}
    for p in papers:
        level_attempts.setdefault(p["level"], set()).update(p["totals"])
    pages = [page(p, sorted(level_attempts[p["level"]])) for p in papers]
    doc = f'''<html><head><meta charset="utf-8"><title>Chapter-wise weightage</title><style>
@page {{ size: A4 landscape; margin: 11mm 11mm 12mm; }}
body {{ font: 8.4pt/1.25 "DejaVu Sans", Arial, sans-serif; color: #17242E; margin: 0; }}
section {{ page-break-after: always; }}
section:last-child {{ page-break-after: auto; }}
.eyebrow {{ color: #1F5E8C; font-size: 8pt; letter-spacing: .05em; text-transform: uppercase; font-weight: bold; }}
h1 {{ font-size: 16pt; margin: 2pt 0 3pt; }}
.lede {{ margin: 0 0 6pt; color: #3F4D57; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 0.5pt solid #C8D0D6; padding: 1.6pt 4pt; }}
th {{ background: #E8EEF2; font-size: 7.6pt; text-transform: uppercase; letter-spacing: .02em; text-align: left; }}
td.n, th.n {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
td.ch {{ width: 36%; }}
.k {{ color: #6A7882; font-size: 7.6pt; margin-right: 2pt; }}
.b {{ font-weight: bold; }}
.zero, .na {{ color: #A3AEB6; }}
tfoot td {{ background: #F1F4F6; }}
.bar {{ height: 3pt; background: #E4EAEE; margin-top: 1.5pt; }} .bar i {{ display: block; height: 100%; background: #1F5E8C; }}
.foot {{ color: #5A6872; font-size: 7.6pt; margin-top: 5pt; }}
</style></head><body>{"".join(pages)}
<script>
// one subject per page: shrink a subject that would run onto a second page
const usable = 186 / 25.4 * 96;  // A4 landscape height minus margins, in CSS px
function fit() {{
  for (const s of document.querySelectorAll("section")) {{
    let z = 1;
    s.style.zoom = z;
    while (s.getBoundingClientRect().height > usable && z > 0.45) {{
      z -= 0.02;
      s.style.zoom = z.toFixed(2);
    }}
  }}
}}
</script></body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1040,height:700}}}});await p.emulateMedia({{media:'print'}});"
          f"await p.goto('file://{html_path.resolve()}');await p.evaluate(()=>fit());await p.pdf({{path:{json.dumps(str(out.resolve()))},preferCSSPageSize:true,printBackground:true}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

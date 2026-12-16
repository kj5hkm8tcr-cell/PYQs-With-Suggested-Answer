#!/usr/bin/env python3
"""Printable summary of minimum question sets (one or more chapter result files).

    python scripts/min_question_summary.py <out.pdf> <result.json> [<result.json> ...]
"""

import html
import json
import subprocess
import sys
from pathlib import Path

e = html.escape


def source_kind(qid):
    return "Past paper" if qid.startswith("PYQ") else "RTP" if qid.startswith("RTP") else \
        "MTP" if qid.startswith("MTP") else "Study material"


def main():
    out = Path(sys.argv[1])
    results = [json.loads(Path(p).read_text()) for p in sys.argv[2:]]
    overview, body = "", ""
    grand = 0
    for r in results:
        seen = set()
        counts = {"Past paper": 0, "RTP": 0, "MTP": 0, "Study material": 0}
        unit_rows, chap = "", ""
        for u in r["units"]:
            sel = [q for q in u["selected"] if q["id"] not in seen]
            seen.update(q["id"] for q in u["selected"])
            for q in sel:
                counts[source_kind(q["id"])] += 1
            unit_rows += f"<tr><td>{e(u['unit'])}</td><td class=n>{len(sel)}</td></tr>"
            rows = ""
            for q in u["selected"]:
                first = q["order"] == 1
                what = q.get("covers", []) if first else q.get("unique") or q.get("covers", [])
                label = "Covers" if first else "Adds"
                rows += (f"<tr><td class=n>{q['order']}</td><td><b>{e(q['id'])}</b><br><small>{source_kind(q['id'])}</small></td>"
                         f"<td class=n>{e(str(q.get('marks') or '–'))}</td><td><small>{label}:</small> {e('; '.join(what))}</td></tr>")
            extra = ""
            if u.get("untested_concepts"):
                extra += f"<p class=note><b>In study material but never asked (no question drafted):</b> {e('; '.join(u['untested_concepts']))}</p>"
            chap += (f"<h3>{e(u['unit'])} <small>· {len(u['selected'])} questions</small></h3>"
                     + (f"<table><tr><th>#</th><th>Question</th><th>Marks</th><th>What it covers / adds</th></tr>{rows}</table>" if rows
                        else "<p class=note>No practical question on this unit in any source (theory only).</p>") + extra)
        n = len(seen)
        grand += n
        overview += (f"<tr><th>{e(r['chapter'])}</th><td class=n><b>{n}</b></td>" +
                     "".join(f"<td class=n>{counts[k]}</td>" for k in counts) + "</tr>")
        body += (f"<section><h2>{e(r['chapter'])} <small>· {n} questions</small></h2><table class=units>"
                 f"<tr><th>Unit</th><th>Questions</th></tr>{unit_rows}</table>{chap}</section>")
    doc = f'''<html><head><meta charset="utf-8"><title>Minimum Question Set</title><style>
@page {{ size: A4; margin: 13mm 12mm; }}
body {{ font: 9.3pt/1.35 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 20pt; margin: 0 0 4pt; }} h2 {{ font-size: 15pt; margin: 14pt 0 6pt; color: #203864; }}
h3 {{ font-size: 11.5pt; margin: 12pt 0 4pt; }} small {{ color: #5A6872; font-weight: normal; }}
table {{ border-collapse: collapse; width: 100%; margin: 3pt 0; }}
th, td {{ border: .6pt solid #B9C4CE; padding: 3pt 5pt; vertical-align: top; text-align: left; }}
th {{ background: #E8EEF2; }} td.n {{ text-align: center; white-space: nowrap; }}
tr {{ page-break-inside: avoid; }} section {{ page-break-before: always; }}
table.units {{ width: 60%; }} .note {{ color: #4A5568; margin: 4pt 0; }}
.lede {{ color: #3F4D57; }}
</style></head><body>
<h1>CA Foundation Accounts: minimum question set</h1>
<p class="lede">The fewest questions that cover every adjustment ICAI has examined or practised in three chapters, unit by unit.
Order of preference: past papers, then RTPs and Mock/Model Test Papers, then study-material questions only where they carry a
special treatment no other question has. A question whose adjustments all appear in another kept question is dropped; a question that
overlaps but adds something is kept, and the list shows only what it adds. Solutions are ICAI’s own (see the question books).</p>
<table><tr><th>Chapter</th><th>Questions</th><th>Past papers</th><th>RTP</th><th>MTP</th><th>Study material</th></tr>{overview}
<tr><th>Total</th><td class=n><b>{grand}</b></td><td colspan=4></td></tr></table>
<p class="note">Sources checked: ICAI suggested answers Nov 2022 – Sep 2026 (11 attempts), RTPs Nov 2022 – Jan 2027, MTP June 2023 Series I,
ICAI Model Test Papers 1–10 (2025), study material (May 2027 edition). ICAI’s MTPs from June 2024 onwards need the student login and were not included.</p>
{body}
</body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto('file://{html_path.resolve()}');await p.pdf({{path:{json.dumps(str(out.resolve()))},preferCSSPageSize:true,printBackground:true}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    html_path.unlink()
    print(f"wrote {out} ({grand} questions)")


if __name__ == "__main__":
    main()

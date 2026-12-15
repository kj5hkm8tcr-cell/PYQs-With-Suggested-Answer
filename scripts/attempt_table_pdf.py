#!/usr/bin/env python3
"""The teacher's one-page "Last N Attempt Analysis" table (question rows x attempt columns).

    python scripts/attempt_table_pdf.py <spec.json> <out.pdf>

Uses the same spec as accounts_trend_deck.py: "title", "attempts" (newest first), and "parts"
{row label: {"marks": "5/10", "cells": [one text per attempt]}}. The newest attempt is
highlighted. The table is scaled down to fit one A4 landscape page while it stays readable;
a longer table runs over two pages with the header repeated.
"""

import html
import json
import subprocess
import sys
from pathlib import Path

import pypdf


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    e = html.escape
    cols = spec["attempts"]
    head = "".join(f'<th{" class=new" if i == 0 else ""}>{e(c)}</th>' for i, c in enumerate(cols))
    body = ""
    for row, v in spec["parts"].items():
        cells = "".join(f'<td{" class=new" if i == 0 else ""}>{e(c)}</td>' for i, c in enumerate(v["cells"]))
        body += f"<tr><td>{e(row)}</td><td>{e(v['marks'])}</td>{cells}</tr>"
    foot = f'<p class="foot">{e(spec["footnote"])}</p>' if spec.get("footnote") else ""
    doc = f'''<html><head><meta charset="utf-8"><style>
@page {{ size: A4 landscape; margin: 10mm 9mm; }}
body {{ font: 8pt/1.18 Arial, "Liberation Sans", sans-serif; color: #000; margin: 0; }}
table {{ border-collapse: collapse; width: 100%; table-layout: fixed; }}
td, th {{ border: 1pt solid #000; padding: 2pt 3pt; text-align: center; vertical-align: middle; }}
.title td {{ background: #203864; color: #fff; font-weight: bold; font-size: 15pt; padding: 8pt 4pt; }}
th {{ background: #DCE6F2; font-weight: bold; }}
td.new {{ background: #FFF3CC; font-weight: bold; }}
th.new {{ background: #FFD966; }}
col.q {{ width: 5.5%; }} col.m {{ width: 6.5%; }}
tr {{ page-break-inside: avoid; }}
.foot {{ font-size: 7.5pt; margin: 4pt 0 0; }}
</style></head><body>
<table><colgroup><col class="q"><col class="m">{"<col>" * len(cols)}</colgroup>
<thead><tr class="title"><td colspan="{len(cols) + 2}">{e(spec["title"])}</td></tr>
<tr><th>Q. No.</th><th>Marks</th>{head}</tr></thead>
<tbody>{body}</tbody></table>{foot}</body></html>'''
    html_path = out.with_suffix(".table.html")
    html_path.write_text(doc)
    # one page if it stays readable; otherwise a readable size over more pages (header repeats)
    for scale in (1, 0.92, 0.85, 0.78, 0.72, 0.66, 0.7):
        js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
              f"await p.goto('file://{html_path.resolve()}');await p.pdf({{path:{json.dumps(str(out.resolve()))},"
              f"preferCSSPageSize:true,printBackground:true,scale:{scale}}});await b.close();}})();")
        subprocess.run(["node", "-e", js], check=True)
        if len(pypdf.PdfReader(out).pages) == 1 or scale == 0.7:
            break
    html_path.unlink()
    print(f"wrote {out} (scale {scale})")


if __name__ == "__main__":
    main()

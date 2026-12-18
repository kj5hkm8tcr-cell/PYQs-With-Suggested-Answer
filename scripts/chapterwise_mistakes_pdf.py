#!/usr/bin/env python3
"""Chapter-wise sheet of the mistakes ICAI's examiners flagged (from a chapter-wise JSON).

    python scripts/chapterwise_mistakes_pdf.py <chapterwise.json> <out.pdf>

Points within a chapter are ordered by how many reports flagged them.
"""

import html
import json
import subprocess
import sys
from pathlib import Path

e = html.escape
NAMES = {"01": "Jan", "05": "May", "06": "June", "09": "Sep", "11": "Nov", "12": "Dec"}


def att(a):
    y, m = a.split("-")
    return f"{NAMES.get(m, m)} {y[2:]}"


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    reports = sorted({a for c in spec["chapters"] for s in c["sections"] for p in s["points"] for a in p["attempts"]})
    n = len(reports)
    body = ""
    for c in spec["chapters"]:
        inner = ""
        for s in c["sections"]:
            pts = sorted(s["points"], key=lambda p: -len(p["attempts"]))
            items = "".join(
                f'<li><span class="badge{" hot" if len(p["attempts"]) > 1 else ""}">{len(p["attempts"])} of {n}</span>'
                f'<span class="t">{e(p["text"])} <small>({", ".join(att(a) for a in sorted(p["attempts"], reverse=True))})</small></span></li>'
                for p in pts) or '<li class="none">No mistakes flagged by ICAI in these reports.</li>'
            head = f'<h3>{e(s["heading"])}</h3>' if s.get("heading") else ""
            inner += f"{head}<ul>{items}</ul>"
        body += f'<div class="ch"><h2>{e(c["chapter"])}</h2>{inner}</div>'
    doc = f'''<html><head><meta charset="utf-8"><title>Examiners' mistakes chapter-wise</title><style>
@page {{ size: A4; margin: 11mm 11mm 12mm; }}
body {{ font: 9.6pt/1.38 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 17pt; margin: 0 0 3pt; color: #203864; }}
.lede {{ color: #4A5568; margin: 0 0 8pt; }}
.ch {{ border: 1pt solid #C8D0D6; border-radius: 5pt; padding: 5pt 9pt 6pt; margin: 0 0 7pt; page-break-inside: avoid; }}
h2 {{ font-size: 12pt; margin: 0 0 3pt; color: #203864; }}
h3 {{ font-size: 10pt; margin: 5pt 0 2pt; color: #B85A14; }}
ul {{ list-style: none; margin: 0; padding: 0; }}
li {{ display: flex; gap: 6pt; padding: 2pt 0; border-top: .5pt dotted #D6DCE1; }}
li:first-child {{ border-top: none; }}
.badge {{ flex: none; width: 34pt; text-align: center; font-size: 7.6pt; font-weight: bold; color: #fff; background: #8A949C; border-radius: 6pt; height: 11pt; line-height: 11pt; margin-top: 1pt; }}
.badge.hot {{ background: #C0392B; }}
small {{ color: #6A7882; }}
li.none {{ color: #6A7882; font-style: italic; }}
</style></head><body>
<h1>{e(spec["title"])}</h1>
<p class="lede">{e(spec["source"])}. Red badge = flagged in more than one report. Fix these first.</p>
{body}</body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps(html_path.resolve().as_uri())});await p.pdf({{path:{json.dumps(str(out.resolve()))},"
          f"preferCSSPageSize:true,printBackground:true}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    html_path.unlink()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

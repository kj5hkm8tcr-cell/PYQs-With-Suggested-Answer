#!/usr/bin/env python3
"""Chapter-wise sheet of the mistakes ICAI's examiners flagged (from a chapter-wise JSON).

    python scripts/chapterwise_mistakes_pdf.py <chapterwise.json> <out.pdf>

Each point: what students did wrong, then what ICAI's answer does. Ordered by how many reports flagged it.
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
                f'<li><span class="t">{e(p["text"])} <small>({", ".join(att(a) for a in sorted(p["attempts"], reverse=True))})</small>'
                + (f'<span class="fix"><b>What we should do:</b> {e(p["fix"])}</span>' if p.get("fix") else "")
                + '</span></li>'
                for p in pts) or '<li class="none">No mistakes flagged by ICAI in these reports.</li>'
            head = f'<h3>{e(s["heading"])}</h3>' if s.get("heading") else ""
            inner += f"{head}<ol>{items}</ol>"
        keep = " keep" if sum(len(x["points"]) for x in c["sections"]) <= 6 else ""
        body += f'<div class="ch{keep}"><h2>{e(c["chapter"])}</h2>{inner}</div>'
    doc = f'''<html><head><meta charset="utf-8"><title>Examiners' mistakes chapter-wise</title><style>
@page {{ size: A4; margin: 11mm 11mm 12mm; }}
body {{ font: 9.6pt/1.38 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 17pt; margin: 0 0 3pt; color: #203864; }}
.lede {{ color: #4A5568; margin: 0 0 8pt; }}
.ch {{ border: 1pt solid #C8D0D6; border-radius: 5pt; padding: 5pt 9pt 6pt; margin: 0 0 7pt; }}
li {{ page-break-inside: avoid; }}
.ch.keep {{ page-break-inside: avoid; }}
h2, h3 {{ page-break-after: avoid; }}
h2 {{ font-size: 12pt; margin: 0 0 3pt; color: #203864; }}
h3 {{ font-size: 10pt; margin: 5pt 0 2pt; color: #B85A14; }}
ol {{ margin: 0; padding-left: 15pt; }}
li {{ padding: 2.5pt 0 2.5pt 2pt; border-top: .5pt dotted #D6DCE1; }}
li::marker {{ font-weight: bold; color: #203864; }}
.fix {{ display: block; margin-top: 1.5pt; padding: 1.5pt 6pt; background: #EEF6EF; border-left: 2pt solid #2E7D4F; color: #1F4D33; }}
li:first-child {{ border-top: none; }}
small {{ color: #6A7882; }}
li.none {{ list-style: none;  color: #6A7882; font-style: italic; }}
</style></head><body>
<h1>{e(spec["title"])}</h1>
<p class="lede">{e(spec["source"])}. Each point says what students did wrong in ICAI’s exam, followed by what ICAI’s suggested answer does. The attempts in brackets show where ICAI flagged it; points flagged in more than one attempt come first.</p>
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

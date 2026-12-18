#!/usr/bin/env python3
"""Adjustment & treatment guide PDF from a treat-<chapter>.json file.

    python scripts/treatment_guide_pdf.py <treat.json> <out.pdf> "<title>"

Each adjustment is a card: ICAI's treatment in plain English, where it goes, the journal entry,
a small example, the common mistake, and where ICAI solves it.
"""

import html
import json
import subprocess
import sys
from pathlib import Path

def e(t):
    return html.escape(str(t).replace(" -> ", " → ").replace("->", "→"))


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out, title = Path(sys.argv[2]), sys.argv[3]
    total = sum(len(u["items"]) for u in spec["units"])
    toc = "".join(f"<li>{e(u['unit'])} <small>· {len(u['items'])} adjustments</small></li>" for u in spec["units"])
    body = ""
    for u in spec["units"]:
        cards = ""
        for k, it in enumerate(u["items"], 1):
            rows = f'<p class="tr">{e(it["treatment"])}</p>'
            if it.get("where"):
                rows += f'<p><span class="lab">Where</span>{e(it["where"])}</p>'
            if it.get("entry"):
                lines = [x.strip() for x in it["entry"].replace(" / ", "\n").replace("; ", "\n").split("\n") if x.strip()]
                lines = [("    " + x) if x.startswith("To ") else x for x in lines]
                rows += f'<p><span class="lab">Entry</span></p><pre>{e(chr(10).join(lines))}</pre>'
            if it.get("example"):
                rows += f'<p><span class="lab">Example</span>{e(it["example"])}</p>'
            if it.get("mistake"):
                rows += f'<p class="mis"><span class="lab">Common mistake</span>{e(it["mistake"])}</p>'
            if it.get("refs"):
                rows += f'<p class="refs">See: {e(" · ".join(it["refs"]))}</p>'
            cards += f'<div class="card"><h4><span class="n">{k}</span>{e(it["name"])}</h4>{rows}</div>'
        intro = f'<p class="intro">{e(u["intro"])}</p>' if u.get("intro") else ""
        body += f'<section><h2>{e(u["unit"])}</h2>{intro}{cards}</section>'
    doc = f'''<html><head><meta charset="utf-8"><title>{e(title)}</title><style>
@page {{ size: A4; margin: 12mm 11mm 13mm; }}
body {{ font: 9.4pt/1.38 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 19pt; margin: 0 0 4pt; color: #203864; }}
h2 {{ font-size: 13.5pt; margin: 0 0 3pt; color: #203864; border-bottom: 1.5pt solid #203864; padding-bottom: 2pt; }}
section {{ page-break-before: always; }}
.intro {{ color: #4A5568; margin: 3pt 0 6pt; }}
.card {{ border: .8pt solid #C8D0D6; border-radius: 4pt; padding: 4pt 8pt 5pt; margin: 0 0 5pt; page-break-inside: avoid; }}
h4 {{ font-size: 10.2pt; margin: 0 0 2pt; display: flex; gap: 5pt; align-items: baseline; }}
.n {{ color: #fff; background: #203864; border-radius: 7pt; font-size: 7.5pt; padding: 0 5pt; }}
p {{ margin: 1.5pt 0; }}
.tr {{ font-size: 9.6pt; }}
.lab {{ display: inline-block; min-width: 48pt; font-weight: bold; color: #55636E; font-size: 8pt; text-transform: uppercase; letter-spacing: .03em; margin-right: 4pt; }}
pre {{ font: 8.6pt/1.35 "DejaVu Sans Mono", monospace; background: #F2F5F7; border-left: 2pt solid #203864; margin: 1pt 0 2pt; padding: 2pt 6pt; white-space: pre-wrap; }}
.mis {{ color: #A93226; }}
.refs {{ color: #6A7882; font-size: 8pt; }}
.lede {{ color: #3F4D57; }}
small {{ color: #6A7882; }}
</style></head><body>
<h1>{e(title)}</h1>
<p class="lede">Every adjustment ICAI’s questions use in this chapter, with ICAI’s treatment in plain English and where ICAI
solves it (past papers first, then the study material, RTPs and Mock/Model Test Papers). {total} adjustments.</p>
<ul>{toc}</ul>
<p class="lede">“SM” = ICAI study material (May 2027 edition); “PYQ” = ICAI suggested answers; RTP / MTP = ICAI Revision and
Mock/Model Test Papers. Common mistakes are from ICAI’s Examiners’ Comments where available.</p>
{body}</body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps(html_path.resolve().as_uri())});await p.pdf({{path:{json.dumps(str(out.resolve()))},"
          f"preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',"
          f"footerTemplate:'<div style=\"font-size:7pt;color:#777;width:100%;text-align:center\"><span class=pageNumber></span>/<span class=totalPages></span></div>'}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    html_path.unlink()
    print(f"wrote {out} ({total} adjustments)")


if __name__ == "__main__":
    main()

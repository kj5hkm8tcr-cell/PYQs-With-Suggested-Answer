#!/usr/bin/env python3
"""One-view digest of ICAI's "Examiners' Comments on the Performance of the Examinees".

    python scripts/examiners_digest.py <out.pdf> <digest.json> [<digest.json> ...]

Each digest.json: {"papers": [{"paper", "attempts": [{"attempt", "items": [{"q", "chapter",
"mistakes", "type", "advice"}]}], "recurring": [{"point", "attempts", "type"}]}]} (see the
task notes). Renders an A4 PDF: coverage, then per paper the mistakes ICAI flagged in more than
one attempt, then attempt-wise tables.
"""

import html
import json
import subprocess
import sys
from pathlib import Path

e = html.escape
NAMES = {"01": "Jan", "05": "May", "06": "June", "09": "Sep", "11": "Nov", "12": "Dec"}
TYPE_COLOUR = {"concept": "#1F5E8C", "calculation": "#7B4BB0", "presentation": "#B85A14", "interpretation": "#2B8A5E",
               "format": "#B85A14", "theory": "#55636E", "legal provision": "#2B6A8A", "incomplete": "#8A6D1F", "other": "#6F777E"}


def att(a):
    y, m = a.split("-")
    return f"{NAMES.get(m, m)} {y}"


def rating(item):
    """ICAI's performance rating for the question, if the report gives one."""
    r = item.get("performance")
    if not r:
        return ""
    alone = "" if item.get("mistakes") else " <small>(no specific mistake named)</small>"
    return f'<div class="rate">ICAI rating: <b>{e(r)}</b>{alone}</div>'


def pills(types):
    return " ".join(f'<span class="pill" style="background:{TYPE_COLOUR.get(t, "#6F777E")}">{e(t)}</span>' for t in types or [])


def main():
    out = Path(sys.argv[1])
    papers = [p for f in sys.argv[2:] for p in json.loads(Path(f).read_text())["papers"]]
    all_atts = sorted({a["attempt"] for p in papers for a in p["attempts"]}, reverse=True)
    cov = "".join(
        f"<tr><th>{e(p['paper'])}</th>" + "".join(
            "<td class=c>✓</td>" if a in {x['attempt'] for x in p['attempts']} else "<td class='c na'>–</td>" for a in all_atts) + "</tr>"
        for p in papers)
    body = ""
    for p in papers:
        rec = "".join(f"<li>{e(r['point'])} <small>({', '.join(att(a) for a in sorted(r.get('attempts', []), reverse=True))})</small> "
                      f"{pills([r['type']] if isinstance(r.get('type'), str) else r.get('type'))}</li>" for r in p.get("recurring", []))
        sec = f'<section><h2>{e(p["paper"])}</h2>'
        if rec:
            sec += f'<div class="rec"><h3>Mistakes ICAI flagged again and again</h3><ul>{rec}</ul></div>'
        for a in sorted(p["attempts"], key=lambda a: a["attempt"], reverse=True):
            rows = "".join(
                f"<tr><td class=q>{e(i.get('q', ''))}</td><td>{e(i.get('chapter', ''))}</td>"
                f"<td>{rating(i)}<ul>{''.join(f'<li>{e(m)}</li>' for m in i.get('mistakes', []))}</ul>"
                + (f"<div class=adv>ICAI advice: {e(i['advice'])}</div>" if i.get("advice") else "")
                + f"</td><td>{pills(i.get('type'))}</td></tr>"
                for i in a["items"])
            sec += (f"<h3>{att(a['attempt'])}</h3><table><tr><th style='width:9%'>Q</th><th style='width:19%'>Chapter / topic</th>"
                    f"<th>What students did wrong</th><th style='width:13%'>Type</th></tr>{rows}</table>")
        body += sec + "</section>"
    doc = f'''<html><head><meta charset="utf-8"><title>Examiners' Comments Digest</title><style>
@page {{ size: A4; margin: 12mm 11mm 13mm; }}
body {{ font: 9pt/1.35 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 20pt; margin: 0 0 4pt; }} h2 {{ font-size: 15pt; color: #203864; margin: 0 0 6pt; }}
h3 {{ font-size: 11pt; margin: 10pt 0 4pt; }} small {{ color: #5A6872; }}
section {{ page-break-before: always; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: .6pt solid #B9C4CE; padding: 3pt 5pt; vertical-align: top; text-align: left; }}
th {{ background: #E8EEF2; }} td.q {{ font-weight: bold; white-space: nowrap; }}
td.c {{ text-align: center; }} td.na {{ color: #A3AEB6; }}
tr {{ page-break-inside: avoid; }}
ul {{ margin: 0; padding-left: 13pt; }} li {{ margin: 1pt 0; }}
.rate {{ color: #55636E; margin-bottom: 2pt; }}
.adv {{ color: #2B6A3A; margin-top: 2pt; font-style: italic; }}
.pill {{ display: inline-block; color: #fff; border-radius: 6pt; padding: 0 5pt; font-size: 7.4pt; margin: 1pt 0; }}
.rec {{ border: 1pt solid #E0B04A; background: #FFF6DD; border-radius: 4pt; padding: 5pt 9pt; }}
.rec h3 {{ margin-top: 0; }}
.lede {{ color: #3F4D57; }}
</style></head><body>
<h1>Mistakes ICAI’s examiners flagged</h1>
<p class="lede">CA Foundation and Intermediate, from ICAI’s “Examiners’ Comments on the Performance of the Examinees”,
published after each result. For each paper: the mistakes ICAI pointed out in more than one attempt, then every attempt
question by question. Written for students appearing in January 2027.</p>
<h3>Reports covered</h3>
<table><tr><th>Paper</th>{"".join(f"<th class=c>{att(a)}</th>" for a in all_atts)}</tr>{cov}</table>
<p class="lede">ICAI publishes comments for the written papers only (not Foundation Papers 3–4 or the MCQ parts). No report has been
published for Foundation June 2024, Sep 2024 and Jan 2025, or for May 2026 and Sep 2026 at either level.
Source: www.icai.org, Suggested Answers pages.</p>
{body}</body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps(html_path.resolve().as_uri())});await p.pdf({{path:{json.dumps(str(out.resolve()))},preferCSSPageSize:true,printBackground:true,"
          f"displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style=\"font-size:7pt;color:#777;width:100%;text-align:center\">"
          f"Examiners\\' Comments digest · <span class=pageNumber></span>/<span class=totalPages></span></div>'}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    html_path.unlink()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

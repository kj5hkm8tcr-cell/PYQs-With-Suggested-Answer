#!/usr/bin/env python3
"""Chapter-wise standard answer formats PDF (CA Foundation Accounting).

    python scripts/formats_pdf.py <formats.json> <out.pdf>

Block types in the JSON: "T" (two-sided account), "S" (vertical statement with amount columns),
"C" (table with given columns).
"""

import html
import json
import subprocess
import sys
from pathlib import Path


def e(t):
    return html.escape(str(t))


def cell(t):
    t = e(t)
    lead = len(t) - len(t.lstrip(" "))
    return ("&nbsp;" * lead) + t.strip()


def side(lines):
    rows = [[c.strip() if i else c.rstrip() for i, c in enumerate(l.split("|"))] for l in lines]
    n = max(len(r) for r in rows)
    out = []
    for r in rows:
        r = r + [""] * (n - len(r))
        tds = "".join(f'<td class="{"amt" if i == n - 1 and n > 1 else ""}">{cell(c)}</td>' for i, c in enumerate(r))
        out.append((tds, r[0].startswith("Particulars")))
    return out, n


def total(n, multi, amt):
    if multi:
        return "<td></td>" + '<td class="amt">xxx</td>' * (n - 1)
    return "<td></td>" * (n - 1) + f'<td class="amt">{e(amt)}</td>'


def block(b):
    if b["t"] == "T":
        (dr, nd), (cr, nc) = side(b["dr"]), side(b["cr"])
        rows = ""
        for i in range(max(len(dr), len(cr))):
            l = dr[i][0] if i < len(dr) else "<td></td>" * nd
            r = cr[i][0] if i < len(cr) else "<td></td>" * nc
            hdr = (i < len(dr) and dr[i][1]) or (i < len(cr) and cr[i][1])
            rows += f'<tr{" class=hdr" if hdr else ""}>{l}<td class="mid"></td>{r}</tr>'
        multi = any(h for _, h in dr + cr)
        tot = b.get("tot", "xxx")
        rows += f'<tr class="tot">{total(nd, multi, tot)}<td class="mid"></td>{total(nc, multi, tot)}</tr>'
        return (f'<table class="acc"><caption>{e(b["head"])}</caption>'
                f'<tr class="drcr"><td colspan="{nd}">Dr.</td><td class="mid"></td><td colspan="{nc}" style="text-align:right">Cr.</td></tr>{rows}</table>')
    if b["t"] == "S":
        cols = b["cols"]
        head = "".join(f'<th class="amt">{e(c)}</th>' for c in cols) if any(cols) else "".join("<th></th>" for _ in cols)
        rows = ""
        for l in b["lines"]:
            l = l + [""] * (1 + len(cols) - len(l))
            rows += "<tr>" + f"<td>{cell(l[0])}</td>" + "".join(f'<td class="amt">{cell(c)}</td>' for c in l[1:1 + len(cols)]) + "</tr>"
        th = f"<tr><th>Particulars</th>{head}</tr>" if cols else ""
        return f'<table class="stmt{"" if cols else " plain"}"><caption>{e(b["head"])}</caption>{th}{rows}</table>'
    cols = b["cols"]
    rows = ""
    for r in b["rows"]:
        r = r + [""] * (len(cols) - len(r))
        rows += "<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r[:len(cols)]) + "</tr>"
    return f'<table class="grid"><caption>{e(b["head"])}</caption><tr>{"".join(f"<th>{e(c)}</th>" for c in cols)}</tr>{rows}</table>'


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    short = "--short" in sys.argv
    toc = "".join(f'<li>Ch {c["no"]}. {e(c["chapter"])} <small>· {len(c["formats"])} formats</small></li>' for c in spec["chapters"])
    body = ""
    for c in spec["chapters"]:
        cards = ""
        for k, f in enumerate(c["formats"], 1):
            blocks = "".join(f'<div class="blk">{block(b)}</div>' for b in f["blocks"])
            rules = "".join(f"<li>{e(r)}</li>" for r in f["rules"])
            when = "" if short else f'<p class="when">Used for: {e(f["when"])}</p>'
            refs = "" if short else f'<p class="refs">See: {e(" · ".join(f["refs"]))}</p>'
            cards += (f'<div class="card"><h4><span class="n">{c["no"]}.{k}</span>{e(f["name"])}</h4>'
                      f'{when}{blocks}<ul class="rules">{rules}</ul>{refs}</div>')
        mis = "".join(f"<li>{e(m)}</li>" for m in c["mistakes"])
        if short:
            body += f'<section class="s"><h2>Chapter {c["no"]}: {e(c["chapter"])}</h2>{cards}</section>'
            continue
        body += (f'<section><h2>Chapter {c["no"]}: {e(c["chapter"])}</h2>{cards}'
                 f'<div class="mis"><h5>Where marks were cut (ICAI Examiners’ Comments)</h5><ul>{mis}</ul></div></section>')
    end = ""
    if spec.get("end_link"):
        l = spec["end_link"]
        end = (f'<div class="endlink"><p class="t">{e(l["text"])}</p>'
               f'<p><a href="{e(l["url"])}">▶ {e(l["label"])}</a></p><p class="u">{e(l["url"])}</p></div>')
    gen = "".join(f"<li>{e(g)}</li>" for g in spec["general"])
    doc = f'''<html><head><meta charset="utf-8"><title>{e(spec["title"])}</title><style>
@page {{ size: A4; margin: 11mm 10mm 12mm; }}
body {{ font: 9.2pt/1.35 Arial, "Liberation Sans", sans-serif; color: #17222E; }}
h1 {{ font-size: 18pt; margin: 0 0 4pt; color: #203864; }}
h2 {{ font-size: 13.5pt; color: #203864; border-bottom: 1.5pt solid #203864; padding-bottom: 2pt; margin: 0 0 5pt; }}
section {{ page-break-before: always; }}
section.s {{ page-break-before: auto; margin-top: 8pt; }}
h2 {{ page-break-after: avoid; }}
.card {{ border: .8pt solid #C8D0D6; border-radius: 4pt; padding: 4pt 8pt 5pt; margin: 0 0 6pt; page-break-inside: avoid; }}
h4 {{ font-size: 10.5pt; margin: 0 0 1pt; }}
.n {{ color: #fff; background: #203864; border-radius: 6pt; font-size: 7.5pt; padding: 0 5pt; margin-right: 5pt; }}
.when {{ color: #55636E; margin: 0 0 3pt; font-size: 8.6pt; }}
.blk {{ margin: 3pt 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.4pt; }}
caption {{ font-weight: bold; text-align: center; padding: 1pt 0 2pt; color: #203864; }}
.acc td, .stmt td, .grid td, th {{ border: .5pt solid #B9C3CB; padding: 1.2pt 4pt; vertical-align: top; }}
.acc td {{ border-top: none; border-bottom: none; }}
.acc tr.drcr td {{ border-bottom: .5pt solid #B9C3CB; font-weight: bold; color: #55636E; }}
.acc tr.tot td {{ border-top: .8pt solid #17222E; border-bottom: 1.6pt double #17222E; font-weight: bold; }}
.acc td.mid {{ width: 2pt; background: #17222E; padding: 0; border: none; }}
.acc tr.hdr td, th {{ background: #EEF2F6; font-weight: bold; }}
td.amt, th.amt {{ text-align: right; white-space: nowrap; width: 46pt; }}
.stmt td:first-child {{ width: 70%; }}
.stmt.plain td:first-child {{ width: auto; }}
.rules {{ margin: 3pt 0 2pt; padding-left: 13pt; }}
.rules li {{ margin: 1pt 0; }}
.refs {{ color: #6A7882; font-size: 7.8pt; margin: 2pt 0 0; }}
.mis {{ border: .8pt solid #E3B7B2; background: #FDF3F2; border-radius: 4pt; padding: 3pt 8pt 4pt; page-break-inside: avoid; }}
.mis h5 {{ margin: 0 0 2pt; color: #A93226; font-size: 9.6pt; }}
.mis ul {{ margin: 0; padding-left: 13pt; color: #7B241C; }}
.endlink {{ margin-top: 14pt; border: 1.5pt solid #C0392B; border-radius: 6pt; padding: 10pt 12pt; text-align: center; page-break-inside: avoid; }}
.endlink .t {{ font-size: 12pt; font-weight: bold; color: #203864; margin: 0 0 6pt; }}
.endlink a {{ display: inline-block; background: #C0392B; color: #fff; text-decoration: none; font-weight: bold; font-size: 11pt; padding: 5pt 14pt; border-radius: 5pt; }}
.endlink .u {{ color: #55636E; font-size: 8.5pt; margin: 5pt 0 0; }}
.gen {{ border: 1pt solid #203864; border-radius: 4pt; padding: 4pt 9pt; }}
.gen h3 {{ margin: 0 0 3pt; color: #203864; font-size: 11pt; }}
.lede {{ color: #3F4D57; }}
small {{ color: #6A7882; }}
</style></head><body>
<h1>{e(spec["title"])}</h1>
{"<p class='lede'>Formats as used in ICAI’s study material and suggested answers. Figures shown as xxx.</p>" if short else f"<p class='lede'>Based on {e(spec['source'])}. Each format shows the layout ICAI uses in its suggested answers and study material, the rules to follow, and where ICAI’s examiners cut marks. Figures shown as xxx; sample figures are from the ICAI question cited.</p>"}
<div class="gen"><h3>Format rules for every chapter</h3><ul>{gen}</ul></div>
{"" if short else f"<ul>{toc}</ul>"}
{body}{end}</body></html>'''
    html_path = out.with_suffix(".html")
    html_path.write_text(doc)
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps(html_path.resolve().as_uri())});await p.pdf({{path:{json.dumps(str(out.resolve()))},"
          f"preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',"
          f"footerTemplate:'<div style=\"font-size:7pt;color:#777;width:100%;text-align:center\"><span class=pageNumber></span>/<span class=totalPages></span></div>'}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    html_path.unlink()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

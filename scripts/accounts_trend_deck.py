#!/usr/bin/env python3
"""CA Foundation Accounts: question-wise trend of the last 8 attempts, as a smartboard deck.

    python scripts/accounts_trend_deck.py <out dir> [spec.json]

With a spec, the same deck is built for another paper (see load_spec).

Writes, from one set of data:
  - "<name> (Dark).pptx" / "(Light).pptx"  PowerPoint, 16:9
  - "<name> (Dark).pdf"  / "(Light).pdf"   the PowerPoint converted with LibreOffice
  - "<name> (Interactive).html"            the same slides with A+ / A- and background buttons
"""

import html
import re
import json
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
NAME = "CA Foundation Accounts - Last 8 Attempt Analysis"
ATTEMPTS = ["Sep'26", "May'26", "Jan'26", "Sep'25", "May'25", "Jan'25", "Sep'24", "Jun'24"]
EYEBROW = "CA Foundation · Paper 1 Accounting"
PERIOD = "June 2024 to September 2026"
LATEST = "September 2026"
QUESTIONS = list("123456")       # slide per question; a key "MCQ" groups the MCQ rows
WEIGHT_PAPER = "Paper 1 - Accounting"
WEIGHT_CHAPTERS = None          # None = every chapter, else the chapter keys to show

# question part -> (marks, topic in each attempt, newest first)
PARTS = {
    "1(a)": ("12", ["True & False"] * 8),
    "1(b)": ("4", ["Fundamental Accounting Assumptions", "Accounting Policy and its characteristics – when it changes?",
                   "Accounting Standards & its Advantages", "Generally Accepted Valuation Principles",
                   "Objective of AS, Liability vs Contingent Liability", "Main Functions of Accounting",
                   "Book-Keeping vs Accounting", "Accounting Policy – when it changes? – Cash Basis, Going Concern"]),
    "1(c)": ("4", ["Journal Entries (with GST)", "Return Outward Book", "Journal Entries", "Purchase Book",
                   "Valuation of Inventories", "Sales Return Book", "Rectification of Errors", "Journal Entries"]),
    "2(a)": ("8/10/12", ["Depreciation (10)", "Depreciation (10)", "Rectification of Errors (12)", "Depreciation (8)",
                         "Rectification of Errors (10)", "Depreciation (10)", "BRS (10)", "Rectification of Errors (12)"]),
    "2(b)": ("12/10/8", ["Rectification of Errors (10)", "Rectification of Errors (10)", "Depreciation (8)",
                         "Rectification of Errors (12)", "BRS (10)", "BRS (10)", "BOE (10)", "Depreciation (8)"]),
    "3(a)": ("12/15/10", ["Incomplete Records (10)", "Partnership – Admission (10)", "NPO (10)", "Incomplete Records (12)",
                          "NPO (12)", "Final Accounts (15)", "Final Accounts (10)", "NPO (12)"]),
    "3(b)": ("8/5/10", ["Partnership – Change in Profit Sharing Ratio (10)", "Incomplete Records (10)",
                        "Partnership – Admission (10)", "Valuation & Treatment of Goodwill (8)", "Partnership – Admission (8)",
                        "Partnership – P&L Appropriation (5)", "Partnership – Admission (10)", "Partnership – Dissolution (8)"]),
    "4(a)": ("12/10/15", ["Partnership – Dissolution (10)", "Partnership – Death (10)", "Partnership – Retirement (10)",
                          "Partnership – Admission (12)", "Partnership – Retirement (10)", "Partnership – Death (15)",
                          "Partnership – Retirement (10)", "Partnership – Admission (12)"]),
    "4(b)": ("8/10/5", ["Final A/c (10)", "Final A/c (10)", "Final A/c (10)", "NPO (8)", "Final A/c (10)",
                        "Incomplete Records (5)", "NPO (10)", "Final Accounts (8)"]),
    "5(a)": ("5/10", ["BRS or Valuation of Inventories (5)", "Valuation of Inventories or BRS (5)", "BRS or BOE (5)",
                      "BRS or BOE (5)", "Depreciation (5)", "NPO (10)", "Valuation of Inventories (5)",
                      "Valuation of Inventories (5)"]),
    "5(b)": ("5", ["NPO (5)", "NPO (5)", "Incomplete Records", "Manufacturing A/c", "BOE or Sales Book",
                   "BOE or Inventory Valuation", "Depreciation or Incomplete Records", "Manufacturing or BRS"]),
    "5(c)": ("10/5", ["Company A/cs – Issue, Pro-rata, Calls in Arrears & Advance, Forfeiture (10)",
                      "Company A/cs – Rights Issue, Bonus Issue, Redemption of Debentures (10)",
                      "Company A/cs – Forfeiture & Reissue (10)", "Company A/cs – Redemption of Pref. Shares (10)",
                      "Company A/cs – Bonus & Rights Issue (10)", "Company A/cs – Redemption of Debentures (5)",
                      "Company A/cs – Redemption of Debentures (10)", "Company A/cs – Forfeiture, Reissue, Bonus Issue (10)"]),
    "6(a)": ("15", ["Company A/cs – Redemption of Pref. Shares", "Company A/cs – Issue, Pro-rata, Forfeiture & Reissue",
                    "Company A/cs – Redemption of Pref. Shares + Rights Issue",
                    "Company A/cs – Issue, Pro-rata, Forfeiture & Reissue", "Company A/cs – Issue, Pro-rata, Forfeiture & Reissue",
                    "Company A/cs – Issue, Calls in Arrears & Calls in Advance",
                    "Company A/cs – Issue, Pro-rata, Forfeiture & Re-issue", "Company A/cs – Redemption of Preference Shares"]),
    "6(b)": ("5", ["Double Entry System – Advantages", "Trial Balance? Errors even if Trial Balance agrees?",
                   "Principal Books of A/cs + Rules of Posting", "Valuation of Inventories",
                   "Measurement & Valuation Principles", "Double Entry System", "Periodic vs Perpetual Inventory System",
                   "Advantages of Subsidiary Books"]),
}

QUESTION_NOTES = {
    "1": "1(a) True & False every time. 1(b) is always theory from Chapter 1; 1(c) is a book or journal entries.",
    "2": "Depreciation and Rectification of Errors share Q2 in 6 of 8 attempts; BRS and BOE fill the rest.",
    "3": "Q3 rotates NPO, Incomplete Records and Final Accounts in (a), and Partnership in (b).",
    "4": "4(a) is Partnership every single attempt; 4(b) is usually Final Accounts.",
    "5": "5(a) and 5(b) are short either/or problems; 5(c) is always Company Accounts.",
    "6": "6(a) Company Accounts (15 marks) every time; 6(b) a 5-mark theory question.",
}

STRATEGY = [
    ("Start with", "Q1, then Q6, then Q5: True & False, Company Accounts and the short 5-mark problems first."),
    ("Do not start with", "the big problems: Final Accounts, Partnership, NPO / Incomplete Records."),
    ("Always prepare", "Partnership (every attempt in Q3 or Q4) and Company Accounts (Q5(c) and Q6(a) every time)."),
]

THEMES = {
    "Dark": {"bg": "0E2238", "fg": "F4F1E8", "muted": "A9B8C9", "head": "1E3A5F", "band": "15304D",
             "new": "FFD54A", "new_fg": "14202E", "rule": "3B5878", "bar": "FFD54A"},
    "Light": {"bg": "FBFAF5", "fg": "17222E", "muted": "55636E", "head": "DCE6F2", "band": "EEF2F6",
              "new": "FFE08A", "new_fg": "17222E", "rule": "B9C4CE", "bar": "1F5E8C"},
}


SHORT = {"Financial Statements of Not-for-Profit Organisations": "NPO Financial Statements",
         "Preparation of Final Accounts of Sole Proprietors": "Final Accounts (Sole Proprietors)",
         "Bills of Exchange and Promissory Notes": "Bills of Exchange & Promissory Notes"}


def weightage():
    papers = json.loads((ROOT / "analysis" / "chapter-weightage.json").read_text())
    p = next(x for x in papers if x["paper"] == WEIGHT_PAPER)
    keys = [k for k in p["chapters"] if WEIGHT_CHAPTERS is None or k in WEIGHT_CHAPTERS]
    grand = sum(sum(p["marks"][k].values()) for k in keys)
    rows = [(SHORT.get(p["chapters"][k], p["chapters"][k]), 100 * sum(p["marks"][k].values()) / grand) for k in keys]
    return sorted(rows, key=lambda r: -r[1])


def part_group(key):
    """Slide a table row belongs to: "1" for "1(a)"; MCQ rows 1-10 on "MCQ", later ones on "MCQ2"."""
    head = key.split("(")[0].split(" ")[0]
    if head == "MCQ":
        return "MCQ2" if int(re.search(r"\d+", key).group()) > 10 else "MCQ"
    return head


def qtitle(q):
    return "MCQs (Part I)" if q.startswith("MCQ") else f"Question {q}"


def slides():
    """Slide content shared by the PowerPoint and the interactive page."""
    out = [{"kind": "title"}]
    for q in QUESTIONS:
        parts = [k for k in PARTS if part_group(k) == q]
        out.append({"kind": "question", "q": q, "parts": parts, "note": QUESTION_NOTES.get(q, "")})
    out.append({"kind": "sep26"})
    out.append({"kind": "weightage", "rows": weightage()})
    if STRATEGY:
        out.append({"kind": "strategy"})
    return out


# ---------------------------------------------------------------- PowerPoint
def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, s, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = s
    r.font.size, r.font.bold, r.font.name = Pt(size), bold, "Arial"
    r.font.color.rgb = rgb(color)
    return box


def table(slide, data, widths, top, height, th, sizes, highlight_row=None):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(top), Inches(sum(widths)), Inches(height))
    tb = shape.table
    for j, w in enumerate(widths):
        tb.columns[j].width = Inches(w)
    for i in range(rows):
        for j in range(cols):
            c = tb.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.07)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if i == 0:
                fill, fg, bold = th["head"], th["fg"] if th is THEMES["Dark"] else th["fg"], True
            elif i == highlight_row:
                fill, fg, bold = th["new"], th["new_fg"], True
            else:
                fill, fg, bold = (th["band"] if i % 2 else th["bg"]), th["fg"], j == 0
            c.fill.fore_color.rgb = rgb(fill)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = data[i][j]
            r.font.size, r.font.bold, r.font.name = Pt(sizes[0] if i == 0 else sizes[1]), bold, "Arial"
            r.font.color.rgb = rgb(fg)


def build_pptx(theme_name, out):
    th = THEMES[theme_name]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def new():
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(th["bg"])
        return s

    def heading(s, title, sub=None):
        text(s, 0.5, 0.25, 12.3, 0.8, title, 36, th["fg"], bold=True)
        if sub:
            text(s, 0.5, 0.95, 12.3, 0.5, sub, 18, th["muted"])

    for sl in slides():
        s = new()
        if sl["kind"] == "title":
            text(s, 0.8, 1.6, 11.7, 0.6, EYEBROW.upper(), 18, th["bar"], bold=True)
            text(s, 0.8, 2.2, 11.7, 2.0, f"Last {len(ATTEMPTS)} Attempt Analysis", 60, th["fg"], bold=True)
            text(s, 0.8, 3.6, 11.7, 1.2, f"Which chapter came in which question: {PERIOD}",
                 24, th["muted"])
            text(s, 0.8, 6.4, 11.7, 0.5, "Source: ICAI question papers and suggested answers", 14, th["muted"])
        elif sl["kind"] == "question":
            parts = sl["parts"]
            heading(s, f"{qtitle(sl['q'])}: what came in each attempt", sl["note"])
            data = [["Attempt"] + [f"{p}  ({PARTS[p][0]} marks)" for p in parts]] + \
                [[a] + [PARTS[p][1][i] for p in parts] for i, a in enumerate(ATTEMPTS)]
            first = 1.35
            need = [max(14, max(len(t) for t in PARTS[p][1])) ** 0.8 for p in parts]
            widths = [first] + [(12.3 - first) * n / sum(need) for n in need]
            # long cells (several MCQ topics in one) need a smaller font to keep 8 rows on the slide
            per_line = max(len(c) / w for row in data[1:] for c, w in zip(row[1:], widths[1:]))
            body = 18 if len(parts) < 3 else 17
            body = 15 if per_line > 18 else body
            body = 14 if per_line > 22 else body
            body = 12 if per_line > 24 or (len(parts) == 1 and per_line > 18) else body
            table(s, data, widths, 1.5, 5.8, th, (20, body), highlight_row=1)
        elif sl["kind"] == "sep26":
            keys = [k for k in PARTS if not k.startswith("MCQ")]
            heading(s, f"{LATEST} paper at a glance",
                    "Highlighted row in every question slide" + ("; MCQs on their own slides" if len(keys) < len(PARTS) else ""))
            half = (len(keys) + 1) // 2
            glance = 17 if half <= 7 else 15
            for col, chunk in enumerate((keys[:half], keys[half:])):
                data = [["Q", ATTEMPTS[0]]] + [[k, PARTS[k][1][0]] for k in chunk]
                shape_left = 0.5 + col * 6.25
                tbl = s.shapes.add_table(len(data), 2, Inches(shape_left), Inches(1.6), Inches(6.0), Inches(5.2)).table
                tbl.columns[0].width, tbl.columns[1].width = Inches(1.0), Inches(5.0)
                for i, row in enumerate(data):
                    for j, v in enumerate(row):
                        c = tbl.cell(i, j)
                        c.fill.solid()
                        c.fill.fore_color.rgb = rgb(th["head"] if i == 0 else (th["band"] if i % 2 else th["bg"]))
                        c.vertical_anchor = MSO_ANCHOR.MIDDLE
                        r = c.text_frame.paragraphs[0].add_run()
                        r.text = v
                        r.font.size, r.font.name, r.font.bold = Pt(22 if i == 0 else glance + 3 if half <= 7 else glance), "Arial", i == 0 or j == 0
                        r.font.color.rgb = rgb(th["fg"])
        elif sl["kind"] == "weightage":
            heading(s, "Chapter weightage: last 8 attempts",
                    f"Share of all marks set, {PERIOD} (optional questions included)")
            y = 1.6
            top = sl["rows"][0][1]
            step = min(0.48, 5.6 / len(sl["rows"]))
            size = 20 if step >= 0.45 else 17
            for name, pct in sl["rows"]:
                text(s, 0.5, y, 5.4, 0.42, name, size, th["fg"])
                bar = s.shapes.add_shape(1, Inches(6.0), Inches(y + 0.1), Inches(5.6 * pct / top), Inches(0.3))
                bar.fill.solid()
                bar.fill.fore_color.rgb = rgb(th["bar"])
                bar.line.fill.background()
                text(s, 11.75, y, 1.1, 0.42, f"{pct:.1f}%", size, th["fg"], bold=True, align=PP_ALIGN.RIGHT)
                y += step
        elif sl["kind"] == "strategy":
            heading(s, "In the exam: which question first?")
            y = 1.6
            for label, body in STRATEGY:
                text(s, 0.5, y, 3.6, 1.2, label, 28, th["bar"], bold=True)
                text(s, 4.1, y, 8.7, 1.4, body, 26, th["fg"])
                y += 1.7
    prs.save(out)


# ---------------------------------------------------------------- Interactive page
def build_html(out):
    e = html.escape
    secs = []
    for sl in slides():
        if sl["kind"] == "title":
            secs.append(f'<section class="title"><p class="eyebrow">{e(EYEBROW)}</p>'
                        f'<h1>Last {len(ATTEMPTS)} Attempt Analysis</h1><p class="sub">Which chapter came in which question: '
                        f'{PERIOD}</p><p class="src">Source: ICAI question papers and suggested answers</p></section>')
        elif sl["kind"] == "question":
            parts = sl["parts"]
            head = "".join(f"<th>{p} <small>({PARTS[p][0]})</small></th>" for p in parts)
            body = "".join(f'<tr{" class=new" if i == 0 else ""}><th>{a}</th>' +
                           "".join(f"<td>{e(PARTS[p][1][i])}</td>" for p in parts) + "</tr>"
                           for i, a in enumerate(ATTEMPTS))
            secs.append(f'<section><h2>{e(qtitle(sl["q"]))}: what came in each attempt</h2>'
                        f'<table><tr><th>Attempt</th>{head}</tr>{body}</table><p class="note">{e(sl["note"])}</p></section>')
        elif sl["kind"] == "sep26":
            body = "".join(f"<tr><th>{k}</th><td>{e(v[1][0])}</td></tr>" for k, v in PARTS.items())
            secs.append(f'<section><h2>{e(LATEST)} paper at a glance</h2><table class="two">'
                        f'<tr><th>Q</th><th>{e(ATTEMPTS[0])}</th></tr>{body}</table></section>')
        elif sl["kind"] == "weightage":
            top = sl["rows"][0][1]
            body = "".join(f'<div class="w"><span>{e(n)}</span><i style="width:{100 * p / top:.0f}%"></i><b>{p:.1f}%</b></div>'
                           for n, p in sl["rows"])
            secs.append(f'<section><h2>Chapter weightage: last 8 attempts</h2>'
                        f'<p class="note">Share of all marks set, {PERIOD}</p>{body}</section>')
        elif sl["kind"] == "strategy":
            body = "".join(f'<div class="s"><b>{e(a)}</b><span>{e(b)}</span></div>' for a, b in STRATEGY)
            secs.append(f'<section><h2>In the exam: which question first?</h2>{body}</section>')
    doc = (Path(__file__).with_name("accounts_trend_deck.html").read_text()
           .replace("<!--SLIDES-->", "\n".join(secs)))
    out.write_text(doc)


def load_spec(path):
    """Replace the Accounts data with another paper's (JSON with the same names, lower case)."""
    spec = json.loads(Path(path).read_text())
    g = globals()
    for key in ("name", "attempts", "eyebrow", "period", "questions", "question_notes", "strategy",
                "weight_paper", "weight_chapters", "short", "latest"):
        if key in spec:
            g[key.upper()] = spec[key]
    if "parts" in spec:
        g["PARTS"] = {k: (v["marks"], v["cells"]) for k, v in spec["parts"].items()}


def main():
    out = Path(sys.argv[1])
    if len(sys.argv) > 2:
        load_spec(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for t in THEMES:
        pptx = out / f"{NAME} ({t}).pptx"
        build_pptx(t, pptx)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out), str(pptx)],
                       check=True, capture_output=True)
        print("wrote", pptx.name, "and its PDF")
    build_html(out / f"{NAME} (Interactive).html")
    print("wrote interactive page")


if __name__ == "__main__":
    main()

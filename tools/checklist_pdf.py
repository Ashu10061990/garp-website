#!/usr/bin/env python3
"""Writes the checklists in content/downloads/ as PDFs in public/files/, to download and print.

    python3 tools/checklist_pdf.py     then python3 tools/build.py (which stops if a PDF is older than its text)

Needs reportlab (pip install reportlab), on the machine that edits a checklist only: the PDFs are committed, so the
daily rebuild and the pull request check need the standard library alone. The firm's name is in plain type and there is
no logo (ICAI). reportlab's own fonts have no rupee sign: write "Rs" in the checklists.
"""
import re

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import build as B

NAVY, INK, MUTE, LINE, TINT = (HexColor(x) for x in ("#12355b", "#26323f", "#5b6875", "#cfd7df", "#f3f6f9"))
P = ParagraphStyle("p", fontName="Helvetica", fontSize=9.6, leading=13.4, textColor=INK, spaceAfter=5)
CELL = ParagraphStyle("c", parent=P, fontSize=8.6, leading=11.4, spaceAfter=0)
HEAD = ParagraphStyle("ch", parent=CELL, fontName="Helvetica-Bold", textColor=NAVY)
TITLE = ParagraphStyle("t", parent=P, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=NAVY, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=P, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=5)
H3 = ParagraphStyle("h3", parent=P, fontName="Helvetica-Bold", fontSize=10.2, leading=14, spaceBefore=5, spaceAfter=3)
SMALL = ParagraphStyle("s", parent=P, fontSize=8.2, leading=11, textColor=MUTE)
WIDTH = A4[0] - 36 * mm - 12          # the frame has 6 points of padding on each side


class Box(Flowable):
    """An empty box to tick."""
    def wrap(self, *a):
        return 9, 11

    def draw(self):
        self.canv.setStrokeColor(NAVY); self.canv.setLineWidth(.9); self.canv.roundRect(0, 1.2, 8, 8, 1.2)


def text(t):
    """Markdown inside a line, as reportlab's own tags."""
    t = B.e(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?:[^)\s]+)\)", r'<a href="\2" color="#12355b"><u>\1</u></a>', t)
    t = re.sub(r"\[([^\]]+)\]\((/[^)\s]*)\)", rf'<a href="{B.SITE}\2" color="#12355b"><u>\1</u></a>', t)
    t.encode("cp1252")          # a character the PDF's font cannot draw stops here, not as a black box on paper
    return t


def flow(body):
    out, lines, i = [], body.splitlines(), 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1; continue
        h = re.match(r"(#{2,4})\s+(.*)", s)
        if h:
            out += [CondPageBreak(32 * mm), Paragraph(text(h.group(2)), H2 if len(h.group(1)) == 2 else H3)]; i += 1; continue
        m = B.LIST_ITEM.match(lines[i])
        if m:
            num = re.match(r"\s*(\d+)[.)]", lines[i])
            t = Table([[Paragraph(num.group(1) + "." if num else "\u2022", P) if num or lines[i].lstrip().startswith("* ") else Box(), Paragraph(text(m.group(1)), P)]], colWidths=[16, WIDTH - 16])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            out.append(t); i += 1
            if i >= len(lines) or not B.LIST_ITEM.match(lines[i]):
                out.append(Spacer(1, 5))
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                r = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in r):
                    rows.append(r)
                i += 1
            n = len(rows[0])
            if any(len(r) != n for r in rows):
                raise SystemExit(f"a table row has another number of columns: {rows[0]}")
            first = {2: .32, 3: .26, 4: .22, 5: .16}.get(n, 1 / n)
            t = Table([[Paragraph(text(c), HEAD if k == 0 else CELL) for c in r] for k, r in enumerate(rows)], repeatRows=1,
                      colWidths=[WIDTH * first] + [WIDTH * (1 - first) / (n - 1)] * (n - 1))
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, LINE), ("BACKGROUND", (0, 0), (-1, 0), TINT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
            out += [t, Spacer(1, 8)]; continue
        para = []
        while i < len(lines) and lines[i].strip() and not B.LIST_ITEM.match(lines[i]) and not lines[i].strip().startswith(("|", "#")):
            para.append(lines[i].strip()); i += 1
        out.append(Paragraph(text(" ".join(para)), P))
    return out


def write(m):
    f = B.PUB / "files" / f"{m['slug']}.pdf"
    checked = B.nice(B.date_of(m, "checked"))

    def frame(c, doc):
        c.setFont("Helvetica-Bold", 9); c.setFillColor(NAVY); c.drawString(18 * mm, A4[1] - 13 * mm, B.FIRM_TEXT)
        c.setFont("Helvetica", 8.4); c.setFillColor(MUTE); c.drawString(18 * mm, A4[1] - 17 * mm, "Chartered Accountants")
        c.drawRightString(A4[0] - 18 * mm, A4[1] - 13 * mm, f"Checked on {checked}")
        c.setStrokeColor(LINE); c.line(18 * mm, A4[1] - 20 * mm, A4[0] - 18 * mm, A4[1] - 20 * mm)
        c.setFont("Helvetica", 7.6)
        c.drawString(18 * mm, 10 * mm, "General information, not advice on any particular case, and not an advertisement or solicitation.")
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    doc = SimpleDocTemplate(str(f), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=26 * mm, bottomMargin=18 * mm,
                            title=m["title"], author=B.FIRM_TEXT, subject=m["summary"], keywords=B.checklist_stamp(m), invariant=1, lang="en-IN")
    doc.build([Paragraph(text(m["title"]), TITLE), Paragraph(text(m["summary"]), SMALL), Spacer(1, 4)] + flow(m["body"])
              + [Spacer(1, 10), Paragraph("The officer or portal may ask for more. Confirm the current form, fee and limit on the official portal before applying.", SMALL)],
              onFirstPage=frame, onLaterPages=frame)
    if B.checklist_stamp(m).encode() not in f.read_bytes():
        raise SystemExit(f"{f.name}: the stamp is not readable in the PDF")
    print(f"{f.name}: {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    (B.PUB / "files").mkdir(exist_ok=True)
    keep = {m["slug"] + ".pdf" for m in B.DOWNLOADS}
    for old in (B.PUB / "files").glob("*.pdf"):
        if old.name not in keep:
            old.unlink()
    for m in B.DOWNLOADS:
        write(m)

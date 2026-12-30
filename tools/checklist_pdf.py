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


class FlowRow(Flowable):
    """One box of a process flow, with the arrow to the next below it. A check has its other answer in a box at the side."""
    W, GAP = 250, 14

    def __init__(self, kind, a, b, last):
        super().__init__()
        self.kind, self.last, self.on = kind, last, None
        white = kind in ("start", "end")
        st = ParagraphStyle("f", parent=CELL, fontSize=9.2, leading=12, alignment=1, textColor=HexColor("#ffffff") if white else INK,
                            fontName="Helvetica" if kind == "step" else "Helvetica-Bold")
        self.side = None
        t = text(a)
        if kind == "check":
            self.on = "Yes" if b[0] == "No" else "No"
            self.side = Paragraph(f'<font color="#9c7a45"><b>{b[0]}</b></font>&nbsp; {text(b[1])}', CELL)
        elif b:
            t += f'<br/><font size="7.8" color="{"#d5dfea" if white else "#5b6875"}">{text(b)}</font>'
        self.p = Paragraph(t, st)

    def wrap(self, aw, ah):
        self.ph = self.p.wrap(self.W - (52 if self.kind == "check" else 24), 999)[1]
        self.bh = self.ph + (14 if self.kind == "check" else 11)
        self.sw = WIDTH - self.W - 34
        if self.side:
            self.sh = self.side.wrap(self.sw - 14, 999)[1]
            self.bh = max(self.bh, self.sh + 9)
        self.height = self.bh + (0 if self.last else self.GAP)
        return WIDTH, self.height

    def draw(self):
        c, w, gold = self.canv, self.W, HexColor("#9c7a45")
        y = self.height - self.bh
        c.setLineWidth(1); c.setStrokeColor(NAVY)
        if self.kind == "check":
            c.setFillColor(HexColor("#f3e8d6")); c.setStrokeColor(gold)
            q = c.beginPath(); m = y + self.bh / 2
            q.moveTo(14, y); q.lineTo(w - 14, y); q.lineTo(w, m); q.lineTo(w - 14, y + self.bh); q.lineTo(14, y + self.bh); q.lineTo(0, m); q.close()
            c.drawPath(q, fill=1)
            c.line(w, m, w + 34, m)
            c.setDash(2, 2); c.setFillColor(HexColor("#ffffff")); c.roundRect(w + 34, m - self.sh / 2 - 4.5, self.sw, self.sh + 9, 4, fill=1); c.setDash()
            self.side.drawOn(c, w + 41, m - self.sh / 2)
        else:
            solid = self.kind != "step"
            c.setFillColor(NAVY if solid else HexColor("#ffffff"))
            c.roundRect(0, y, w, self.bh, min(self.bh / 2, 14) if solid else 4, fill=1)
        self.p.drawOn(c, (w - self.p.width) / 2, y + (self.bh - self.ph) / 2)
        if not self.last:
            c.setStrokeColor(NAVY); c.setFillColor(NAVY); c.line(w / 2, y, w / 2, 4)
            q = c.beginPath(); q.moveTo(w / 2 - 3.4, 6); q.lineTo(w / 2 + 3.4, 6); q.lineTo(w / 2, 0); q.close(); c.drawPath(q, fill=1, stroke=0)
            if self.on:
                c.setFont("Helvetica-Bold", 8); c.drawString(w / 2 + 8, 4, self.on)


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
        if s == "```flow":
            q = []; i += 1
            while lines[i].strip() != "```":
                q += [lines[i]] if lines[i].strip() else []; i += 1
            steps = B.flow_steps(q)
            out += [FlowRow(*x, k == len(steps) - 1) for k, x in enumerate(steps)] + [Spacer(1, 12)]; i += 1; continue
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
              + [Spacer(1, 10), Paragraph(B.checklist_note(m), SMALL)],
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

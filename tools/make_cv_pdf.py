"""Build cv/Yolwin_Pariaton_CV.pdf from tools/cv_source.txt (run: python tools/make_cv_pdf.py)."""
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "cv_source.txt"
OUT = ROOT / "cv" / "Yolwin_Pariaton_CV.pdf"
ACCENT, INK, MUTED = HexColor("#0b6e69"), HexColor("#1b1d1f"), HexColor("#5d6166")

base = dict(fontName="Helvetica", fontSize=9.2, leading=11.9, textColor=INK, alignment=TA_LEFT)
S = {
    "name": ParagraphStyle("name", **{**base, "fontName": "Helvetica-Bold", "fontSize": 20, "leading": 24}),
    "title": ParagraphStyle("title", **{**base, "fontSize": 11.5, "leading": 15, "textColor": ACCENT}),
    "contact": ParagraphStyle("contact", **{**base, "fontSize": 8.8, "textColor": MUTED}),
    "h": ParagraphStyle("h", **{**base, "fontName": "Helvetica-Bold", "fontSize": 9.5, "textColor": ACCENT,
                               "spaceBefore": 6, "spaceAfter": 2}),
    "role": ParagraphStyle("role", **{**base, "fontName": "Helvetica-Bold", "spaceBefore": 5}),
    "when": ParagraphStyle("when", **{**base, "fontSize": 8.8, "textColor": MUTED, "alignment": 2}),
    "body": ParagraphStyle("body", **base),
    "bullet": ParagraphStyle("bullet", **{**base, "fontSize": 8.9, "leading": 11.3}),
}


def para(text, style):
    t = escape(text)
    t = re.sub(r"^([^:]{3,40}):", r"<b>\1:</b>", t) if style == "skill" else t
    return Paragraph(t, S["body"] if style == "skill" else S[style])


def bullets(items):
    return ListFlowable([ListItem(Paragraph(escape(i), S["bullet"]), leftIndent=9, value="•")
                         for i in items], bulletType="bullet", start="•", leftIndent=9,
                        bulletFontSize=8, bulletColor=MUTED, spaceBefore=1)


def role_header(line):
    m = re.match(r"(.+?) - (.+) \(([^)]+)\)$", line)
    if not m:
        return [Paragraph(escape(line), S["role"])]
    left = f"<b>{escape(m.group(1))}</b>, {escape(m.group(2))}"
    when = m.group(3).replace(" - ", " to ")
    t = Table([[Paragraph(left, S["body"]), Paragraph(escape(when), S["when"])]],
              colWidths=[132 * mm, 42 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return [t]


def build():
    lines = SRC.read_text(encoding="utf-8").splitlines()
    story = [para("Yolwin Pariaton", "name"), para(lines[1], "title"),
             para(lines[3].replace(" | ", "  ·  "), "contact"), para(lines[4].replace(" | ", "  ·  "), "contact")]
    section, pending = None, []

    def flush():
        nonlocal pending
        if pending:
            story.append(bullets(pending))
            pending = []

    for line in lines[5:]:
        line = line.rstrip()
        if not line:
            continue
        if line.isupper():
            flush()
            section = line
            story += [Paragraph(escape(line.capitalize()), S["h"]),
                      HRFlowable(width="100%", thickness=0.6, color=HexColor("#d9d6cf"), spaceAfter=3)]
        elif line.startswith("- "):
            pending.append(line[2:])
        else:
            flush()
            if section in ("PROFESSIONAL EXPERIENCE", "EDUCATION"):
                story += role_header(line)
            elif section == "SKILLS":
                story.append(para(line, "skill"))
            else:
                story.append(para(line, "body"))
    flush()

    OUT.parent.mkdir(exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=17 * mm, rightMargin=17 * mm,
                            topMargin=13 * mm, bottomMargin=12 * mm, title="Yolwin Pariaton CV",
                            author="Yolwin Pariaton")
    doc.build(story)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    build()

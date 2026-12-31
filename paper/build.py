"""Rebuild the typeset working paper and its vector illustrations."""

import os
import re
from html import escape
from pathlib import Path

from figures import CHARTS, GRAY, HERE, INK, SOFT, TEAL, Chart, W
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

FONTS = Path(os.environ.get("LIBERATION_FONTS", "/usr/share/fonts/truetype/liberation"))
M = (A4[0] - W) / 2
PAGES = [
    "Research article",
    "Experimental design",
    "Numerical methods",
    "Isolated building",
    "Array comparison",
    "District transfer",
    "Discussion",
    "Conclusions and references",
]


def format_text(body):
    text = escape(body)
    text = re.sub(
        r"\[([^]]+)\]\((https://[^)]+)\)",
        r'<link href="\2" color="#006960">\1</link>',
        text,
    )
    return text.replace("Cμ^(3/4)", "Cμ<super>3/4</super>").replace(
        "k(z)^(3/2)", "k(z)<super>3/2</super>"
    )


def typeset(
    c, y, text, font="Body", size=11.6, leading=15, gap=9, col="#1b3040", indent=0
):
    p = Paragraph(
        format_text(text),
        ParagraphStyle(
            "paper", fontName=font, fontSize=size, leading=leading, textColor=col
        ),
    )
    height = p.wrap(W - indent, 800)[1]
    p.drawOn(c, M + indent, y - height)
    return y - height - gap


def table(c, y, block):
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in block.splitlines()
    ]
    del rows[1]
    widths = [
        max(pdfmetrics.stringWidth(s, "Bold", 9.1) for s in col) + 14
        for col in zip(*rows, strict=True)
    ]
    extra = (W - sum(widths)) / len(widths)
    if extra < 0:
        raise ValueError("Wide table")
    for j, row in enumerate(rows):
        if j == 0 or j % 2 == 0:
            c.setFillColor(INK if not j else "#eff4f5")
            c.rect(M, y - 18, W, 18, stroke=0, fill=1)
        x = M
        c.setFont("Bold" if not j else "Sans", 9.1)
        c.setFillColor("white" if not j else INK)
        for i, v in enumerate(row):
            x += widths[i] + extra
            if i == 0:
                c.drawString(M + 7, y - 12.5, v)
            else:
                c.drawRightString(x - 7, y - 12.5, v)
        y -= 18
    c.setStrokeColor(SOFT)
    c.line(M, y, M + W, y)
    return y - 13


def build():
    for name, file in {
        "Body": "Serif-Regular",
        "Title": "Serif-Bold",
        "Sans": "Sans-Regular",
        "Bold": "Sans-Bold",
    }.items():
        pdfmetrics.registerFont(TTFont(name, FONTS / ("Liberation" + file + ".ttf")))
    pages = (HERE / "manuscript.md").read_text().split("<!-- page -->")
    c = Canvas(
        str(HERE / "UrbanFlowBench-v1.0.0.pdf"),
        pagesize=A4,
        invariant=True,
        pageCompression=1,
    )
    c.setAuthor("Abhijith Sivaprasadan")
    c.setTitle(pages[0].splitlines()[0][2:])
    c.setSubject("Pedestrian wind modelling in AIJ Cases A, C and D")
    for i, (page, label) in enumerate(zip(pages, PAGES, strict=True), 1):
        c.setFont("Bold", 9)
        c.setFillColor(TEAL)
        c.drawString(M, 803, "URBANFLOWBENCH    /    1.0.0")
        c.setFillColor(GRAY)
        c.drawRightString(M + W, 803, label.upper())
        c.setStrokeColor(SOFT)
        c.line(M, 794, M + W, 794)
        c.line(M, 49, M + W, 49)
        c.setFont("Sans", 8.5)
        c.drawString(
            M, 33, "A. Sivaprasadan    /    Working paper    /    December 2026"
        )
        c.drawRightString(M + W, 33, f"{i}   /   {len(pages)}")
        c.bookmarkPage(f"p{i}")
        c.addOutlineEntry(label, f"p{i}")
        y = 778
        for block in page.strip().split("\n\n"):
            if block.startswith("# "):
                y = typeset(c, y, block[2:], "Title", 25, 28, 12, INK)
            elif block.startswith("## "):
                y = typeset(c, y - 3, block[3:], "Bold", 15, 18, 7, TEAL)
            elif block.startswith("### "):
                y = typeset(c, y - 2, block[4:], "Bold", 12.3, 15, 7, INK)
            elif block.startswith("|"):
                y = table(c, y, block)
            elif block.startswith("!["):
                caption, name = re.fullmatch(r"!\[(.*)\]\((.*)\.svg\)", block).groups()
                plot, h = CHARTS[name]
                fig = Chart(c, y, h, caption)
                plot(fig)
                y -= fig.finish(HERE / f"{name}.svg") + 5
                y = typeset(c, y, caption, "Sans", 9.25, 12, 13, GRAY)
            elif block.startswith("Table "):
                y = typeset(c, y, block, "Sans", 9.5, 12, 6, GRAY)
            elif block.startswith("> "):
                c.setFillColor("#eff5f5")
                c.rect(M, y - 29, W, 29, fill=1, stroke=0)
                y = typeset(c, y - 6, block[2:], "Body", 12.5, 16, 16, INK, 18)
            elif block.startswith("[") and block[1].isdigit():
                y = typeset(c, y, block, "Body", 10, 12, 6)
            elif block.startswith("Abhijith"):
                y = typeset(c, y, block, "Bold", 12, 15, 4, INK)
            elif block.startswith(("Keywords", "UrbanFlowBench")):
                y = typeset(c, y, block, "Sans", 9.6, 12, 14, GRAY)
            else:
                y = typeset(c, y, block)
        print(f"Page {i} ends at {y:.0f}")
        if y < 50:
            raise ValueError("Page overflow")
        c.showPage()
    c.save()


if __name__ == "__main__":
    build()

"""Produce a reproducible, vector technical report from paper/Fork.md."""

from __future__ import annotations

import argparse
import os
import re
from html import escape
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from .figures import GREY, GRID, INK, LIGHT, PAPER, ROOT, TEAL, TEXT, WIDTH, draw_all

HEIGHT = 840
LEFT = 61
W = 612


def fonts():
    path = os.getenv("FORK_FONT_DIR")
    if not path:
        try:
            import matplotlib

            path = Path(matplotlib.get_data_path()) / "fonts/ttf"
        except ImportError:
            path = Path("/usr/share/fonts/truetype/dejavu")
    for alias, name in dict(
        Body="DejaVuSerif",
        BodyBold="DejaVuSerif-Bold",
        Label="DejaVuSans",
        LabelBold="DejaVuSans-Bold",
        Code="DejaVuSansMono",
    ).items():
        p = Path(path) / (name + ".ttf")
        pdfmetrics.registerFont(TTFont(alias, str(p)))
    for group in ("Body", "Label"):
        pdfmetrics.registerFontFamily(
            group, normal=group, bold=group + "Bold", italic=group, boldItalic=group + "Bold"
        )


def markup(text):
    t = escape(text, quote=False)
    # Math subscripts and Markdown code must never rewrite a link target.
    preserved = []

    def link(m):
        preserved.append(m.group(0))
        return f"FORKURL{len(preserved)}END"

    t = re.sub(r"https://[^ )]+", link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r'<font name="Code">\1</font>', t)
    t = re.sub(
        r"\[([^\]]+)\]\((FORKURL[0-9]+END)\)", r'<link href="\2" color="#006B62">\1</link>', t
    )
    t = re.sub(r"(?<=[a-zA-Z])_\(([a-z0-9+\u2212-]+)\)", r"<sub>\1</sub>", t)
    t = re.sub(
        r"(?<=[a-zA-ZΣμηδ])_(real|imag|proxy|[a-zA-Z0-9])(?![a-zA-Z0-9])", r"<sub>\1</sub>", t
    )
    t = t.replace("x^(k\u22121)", "x<super>k\u22121</super>")
    t = re.sub(r"(?<=[a-zA-Z])_(1[0-9])(?![a-zA-Z0-9])", r"<sub>\1</sub>", t)
    for j, value in enumerate(preserved, 1):
        t = t.replace(f"FORKURL{j}END", value)
    return t.replace("2^i", "2<super>i</super>")


def para(s, size=10, leading=14.5, face="Body", color=TEXT, width=WIDTH):
    p = Paragraph(
        markup(s),
        ParagraphStyle(
            "text",
            fontName=face,
            fontSize=size,
            leading=leading,
            textColor=HexColor(color),
            spaceAfter=0,
            spaceBefore=0,
            splitLongWords=0,
            spaceShrinkage=0,
        ),
    )
    p.wrap(width, 2000)
    for line in p.blPara.lines:
        remain = line[0] if isinstance(line, tuple) else line.extraSpace
        if remain < -1.2:
            raise ValueError("Line overflow " + str(remain) + " " + s)
    return p


def brk(raw):
    out = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        if block.startswith("### "):
            out.append(("sub", block[4:]))
        elif block.startswith("!["):
            k = block.rsplit("/", 1)[1].split(".")[0]
            out.append(("graphic", k))
        elif block.startswith("|"):
            rows = [list(map(str.strip, s.strip("|").split("|"))) for s in block.splitlines()]
            out.append(("table", [rows[0], *rows[2:]]))
        elif block.startswith(">"):
            out.append(("math", [s[1:].strip() for s in block.splitlines()]))
        else:
            out.append(("body", block.replace("\n", " ")))
    return out


def label(c, text, x, y, size, face="Label", color=GREY, align="start"):
    c.setFillColor(HexColor(color))
    c.setFont(face, size)
    method = {"start": c.drawString, "end": c.drawRightString, "middle": c.drawCentredString}[align]
    method(x, HEIGHT - y, text)


def line(c, x1, y, x2, color=GRID, w=0.6):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(w)
    c.line(x1, HEIGHT - y, x2, HEIGHT - y)


def rect(c, x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, HEIGHT - y - h, w, h, fill=1, stroke=0)


def table(c, data, y, rowh, body):
    n = len(data[0])
    if any(len(row) != n for row in data):
        raise ValueError("Table columns")
    size = min(9, body * 0.89)

    def lengths():
        return [
            max(
                pdfmetrics.stringWidth(row[i], "Label" if j else "LabelBold", size)
                for j, row in enumerate(data)
            )
            for i in range(n)
        ]

    while sum(lengths()) + n * 10 > WIDTH:
        size -= 0.08
        if size < 6.9:
            raise ValueError("Table too wide")
    length = lengths()
    bonus = (WIDTH - sum(length)) / n
    start = LEFT
    stops = [LEFT]
    for width in length:
        stops.append(stops[-1] + width + bonus)
    for k, row in enumerate(data):
        if not k:
            rect(c, start, y, WIDTH, rowh, INK)
        elif k % 2 == 1:
            rect(c, start, y, WIDTH, rowh, "#F0F5F6")
        for j, value in enumerate(row):
            right = n > 4 and j > 0
            edge = stops[j + 1] - bonus * 0.48 if right else stops[j] + bonus * 0.48
            face = "LabelBold" if not k or j == 0 else "Label"
            col = PAPER if not k else INK if j == 0 else TEXT
            label(
                c,
                value,
                edge,
                y + rowh * 0.5 + size * 0.34,
                size,
                face,
                col,
                "end" if right else "start",
            )
        y += rowh
    line(c, LEFT, y, LEFT + WIDTH)


def measure(blocks, gs, b, stretch, refs=False):
    font = b - 0.8 if refs else b
    lineh = font * (1.40 + stretch * 0.11)
    after = (4 if refs else 7) + stretch * (3 if refs else 6)
    results = []
    for kind, x in blocks:
        padding = after
        if kind == "body":
            p = para(x, font, lineh, "Label" if refs else "Body")
            h = p.height
        elif kind == "sub":
            p = para(x, 11.7 if not refs else 10.8, 16.8, "LabelBold", INK)
            h = p.height + 4.5
            padding = 3
        elif kind == "graphic":
            p = gs[x]
            h = p.height + 8
            padding = after + 1
        elif kind == "math":
            p = [para(s, b - 0.15, 15.8, "Label", INK, WIDTH - 27) for s in x]
            h = sum(s.height for s in p) + 13
        elif kind == "table":
            rowh = (17.5 if len(x) > 8 else 20.7) * b / 10.1 + stretch * 1.9
            p = (x, rowh)
            h = len(x) * rowh + 3
        results.append((kind, p, h, padding))
    return sum(h + pad for kind, p, h, pad in results) - results[-1][-1], results


def layout(section, gs, num, debug):
    cover = num == 0
    refs = bool(
        re.match(
            r"^\d+  (References|Pulse studies and independent checks|Additional sources)", section
        )
    )
    if cover:
        head = None
        title = "Fork"
        blocks = brk(section.split("\n\n", 1)[1])
        start = 178
    else:
        raw, body = section.split("\n\n", 1)
        title = raw.strip().split("  ", 1)[1]
        head = para(title, 20.2, 24.7, "LabelBold", INK)
        if head.height > 25:
            head = para(title, 18.4, 23, "LabelBold", INK)
        blocks = brk(body)
        start = 80 + head.height + 13
    maxheight = 773 - start
    choices = []
    for i in range(14):
        b = 10.7 - i * 0.13
        for j in range(11):
            stretch = j / 10
            try:
                height, parts = measure(blocks, gs, b, stretch, refs)
            except ValueError:
                continue
            if height <= maxheight:
                merit = (
                    abs(height - maxheight * 0.975) + abs(10.4 - b) * 40 + abs(stretch - 0.4) * 3
                )
                choices.append((merit, b, stretch, height, parts))
        if choices and i > 3:
            break
    if not choices:
        h, _ = measure(blocks, gs, 9, 0, refs)
        raise ValueError(f"Page {num + 1} has {h} pt against {maxheight}")
    _, font, stretch, h, items = min(choices, key=lambda x: x[0])
    if debug:
        print(
            num + 1,
            title,
            "body",
            round(font, 2),
            "stretch",
            stretch,
            "end",
            round(start + h, 1),
            flush=True,
        )
    return title, head, start, font, items


def draw(c, section, gs, num, count, debug=False, *, companion=False):
    title, head, start, font, items = layout(section, gs, num, debug)
    anchor = "page" + str(num + 1)
    c.bookmarkPage(anchor)
    c.addOutlineEntry(title, anchor, 0)
    rect(c, LEFT, 36, 14, 3, TEAL)
    label(c, "FORK    /    PHYSICAL DESIGN VERIFICATION", LEFT + 23, 40, 8, "LabelBold", TEAL)
    label(
        c,
        "RESEARCH NOTE    02" if companion else "RESEARCH REPORT    01",
        W - LEFT,
        40,
        8,
        "Code",
        GREY,
        "end",
    )
    line(c, LEFT, 51, W - LEFT)
    if num == 0:
        label(c, "Fork", LEFT - 2, 114, 54, "LabelBold", INK)
        label(
            c,
            "When can two designs share a measurement?"
            if companion
            else "What is the least evidence a design needs?",
            LEFT,
            151,
            18.4,
            "Body",
            INK,
        )
        label(
            c,
            "EVIDENCE    /    2027" if companion else "v0.4    /    2026",
            W - LEFT,
            111,
            9,
            "Code",
            TEAL,
            "end",
        )
    else:
        label(c, f"{num:02}", LEFT, 70, 9, "Code", TEAL)
        head.drawOn(c, LEFT, HEIGHT - 80 - head.height)
    y = start
    for kind, obj, h, pad in items:
        if kind == "body" or kind == "sub":
            obj.drawOn(c, LEFT, HEIGHT - y - h)
        elif kind == "math":
            rect(c, LEFT, y, WIDTH, h, LIGHT)
            rect(c, LEFT, y, 2, h, TEAL)
            z = y + 5.5
            for line_obj in obj:
                z += line_obj.height
                line_obj.drawOn(c, LEFT + 12, HEIGHT - z)
        elif kind == "graphic":
            obj.pdf(c, LEFT, HEIGHT - y - 2)
        elif kind == "table":
            rows, rowh = obj
            table(c, rows, y + 1, rowh, font)
        y += h + pad
    line(c, LEFT, 790, W - LEFT)
    label(
        c,
        "Evidence transfer   /   Conditional proofs and simulated responses"
        if companion
        else "Local CPU study   /   Simulation and published electrical measurements",
        LEFT,
        806,
        8,
        "Label",
        GREY,
    )
    label(c, f"{num + 1:02} / {count}", W - LEFT, 806, 8, "Code", GREY, "end")
    c.showPage()


def run(path, preview=False, debug=False):
    fonts()
    source = (ROOT / "paper/Fork.md").read_text()
    sections = re.split(r"^## ", source, flags=re.MULTILINE)
    gs = draw_all(not preview)
    if preview:
        from .figures import Drawing

        gs["scaling"] = Drawing(173, "Preview")
    c = Canvas(str(path), pagesize=(W, HEIGHT), pageCompression=1, invariant=1)
    c.setTitle("Fork | What is the least evidence a design needs?")
    c.setAuthor("Fork contributors")
    c.setSubject(
        "Calibration range, adversarial passive circuits and verification of revised loads"
    )
    for i, section in enumerate(sections):
        draw(c, section.strip(), gs, i, len(sections), debug)
    c.save()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "paper/Fork.pdf")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--debug", action="store_true")
    args = p.parse_args()
    run(args.out, args.preview, args.debug)

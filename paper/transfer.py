"""Render the evidence-transfer note and data-driven figures from pinned study records."""

from __future__ import annotations

import argparse
import re
from fractions import Fraction as F
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from extensions.order_prices.calculate import load, saved
from fork.io import require

from .figures import (
    BLUE,
    FIRE,
    GREY,
    GRID,
    HOT,
    INK,
    LIGHT,
    PALE,
    PAPER,
    ROOT,
    TEAL,
    Drawing,
)
from .render import HEIGHT, W, draw, fonts


def pair():
    m = saved("pair")
    job = "C-4-2"
    z = m["trajectories"][job]
    points = [float(F(z[name][10])) for name in ("ordered_mv", "alternative_mv")]
    legend = ["Ordered device", "Extra loss"]
    limit = m["slack_limit_mv"]

    def position(v):
        return 105 + 4000 * (float(v) - 16.94)

    image = Drawing(
        205, "Two responses fit the same readings. The next direct contrast distinguishes them."
    )
    image.description("T1", "The same evidence permits opposite decisions")
    edge = position(limit)
    image.text(0, 33, "Slot 11 mean drop   /   mV", 8.5, GREY, bold=True)
    image.text(edge, 33, "17 mV limit", 8.5, HOT, bold=True, align="middle")
    image.rect(edge, 41, position(17.03) - edge, 59, FIRE)
    for tick in (16.94, 16.96, 16.98, 17.00, 17.02):
        x = position(tick)
        image.line(x, 41, x, 100, HOT if tick == 17 else GRID, 0.9, tick == 17)
        image.text(x, 111, f"{tick:.2f}", 7.7, GREY, align="middle")
    for i, (color, value) in enumerate(zip((TEAL, HOT), points, strict=True)):
        y = 57 + 28 * i
        x = position(value)
        image.text(0, y + 3, legend[i], 8.5, INK, bold=True)
        image.line(105, y, x, y, color, 1.6)
        image.dot(x, y, 3.4, color)
        image.text(x + 8, y + 3, f"{value:.3f}", 8.7, color, bold=True)
    image.line(0, 121, 490, 121, GRID, 0.65)
    image.text(0, 137, "Proposed measurement   /   contrast in µV", 8.5, GREY, bold=True)
    intervals = m["extra_match"]
    for tick in (0, 8, 16, 24, 32):
        x = 111 + tick * 11
        image.line(x, 145, x, 188, GRID, 0.65)
        image.text(x, 199, tick, 8, GREY, align="middle")
    for i, (color, k) in enumerate(
        zip((TEAL, HOT), ("ordered_interval_mv", "alternative_interval_mv"), strict=True)
    ):
        a, b = (int(1000 * F(x)) for x in intervals[k])
        y = 156 + 22 * i
        image.text(0, y + 3, legend[i], 8.5, INK, bold=True)
        image.rect(111 + 11 * a, y - 5.8, 11 * (b - a), 11.6, color)
        image.text(
            111 + 11 * (a + b) / 2, y + 2.8, f"{a} to {b}", 8.4, PAPER, bold=True, align="middle"
        )
    return image


def prices():
    sheet = saved("transfers")["counts"]["50"]
    price = sheet["curve"]
    image = Drawing(
        204,
        "At 50 milliohms within a job, the minimum count goes from 35 to 87 as transfer weakens.",
    )
    image.description("T2", "The price of variation between replicas")
    x0, y0 = 31, 169

    def pos(z):
        return x0 + z * 5.8

    def y(v):
        return y0 - (v - 30) * 2.1

    for c in (35, 50, 65, 80, 87):
        image.text(22, y(c) + 2.5, c, 8, GREY, align="end")
        image.line(x0, y(c), pos(75), y(c), GRID, 0.7)
    for u in (0, 10, 20, 30, 40, 50, 60, 70):
        image.line(pos(u), y(30), pos(u), y(30) + 3, GREY, 0.7)
        image.text(pos(u), 181, str(u), 7.8, GREY, align="middle")
    image.text(31, 32, "Further contrasts over 29 workloads", 8.3, GREY, bold=True)
    image.text(
        247,
        199,
        "Maximum response difference on the same history   /   mΩ",
        8.4,
        GREY,
        align="middle",
    )
    prev = x0
    n = price["exact"]
    for step in price["jumps"]:
        x = pos(float(F(step["above_mohm"])))
        image.line(prev, y(n), x, y(n), TEAL, 1.55)
        image.line(x, y(n), x, y(n + step["extra"]), TEAL, 1.55)
        n += step["extra"]
        prev = x
    image.line(prev, y(n), pos(75), y(n), TEAL, 1.55)
    image.line(x0, y(30), pos(75), y(30), GREY, 0.8)
    for v in (10, 50):
        count = sheet["bills"][str(v)]
        x = pos(v)
        image.dot(x, y(count), 2.6, HOT)
        image.line(x, y(count) - 3, x - 12, y(count) - 13, HOT, 0.8)
        image.text(
            x - 14,
            y(count) - 15,
            f"{count} at {v} mΩ",
            8.3,
            HOT,
            bold=True,
            align="end" if v > 20 else "middle",
        )
    return image


def history():
    rows = load("extensions/order_margin/study.json")["cases"]
    records = sorted((float(F(v["tolerance_mohm"])), k) for k, v in rows.items())
    image = Drawing(171, "Each column is the tolerance of one previously verified workload.")
    image.description("T4", "Vulnerability of the 29 original decisions")
    image.text(0, 32, "Additional resistance tolerated   /   mΩ", 8.4, GREY, bold=True)
    for v in (0, 50, 100, 150, 200, 250):
        y = 150 - 0.41 * v
        image.text(24, y + 2.4, v, 7.7, GREY, align="end")
        image.line(32, y, 482, y, GRID, 0.6)
    for i, (value, k) in enumerate(records):
        x = 36 + 15.35 * i
        height = value * 0.41
        image.rect(x, 150 - height, 10, height, HOT if value < 10 else TEAL)
        if i in (0, 14, 28):
            label = f"{k}    {value:.2f} mΩ"
            col = HOT if i == 0 else TEAL
            off = -24 if i == 28 else 24
            edge = x + 5 + off
            top = 150 - height
            mid = top + 8 if i == 28 else top - 40
            image.line(x + 5, top, edge, mid, col, 0.75)
            image.text(
                edge + (-3 if i == 28 else 3),
                mid + 2,
                label,
                8.5,
                col,
                bold=True,
                align="end" if i == 28 else "start",
            )
    image.text(36, 166, "Five jobs lose their guarantee at a 10 mΩ allowance.", 8.3, GREY)
    return image


def allocation():
    image = Drawing(
        150,
        "Sharing covers two replicas until the eleventh slot. Two distinct direct contrasts are needed there.",
    )
    image.description("T3", "Two replicas on the same read fixture")
    image.text(0, 33, "Read slot", 8.5, GREY, bold=True)
    for i in range(6):
        x = 119 + i * 60
        image.text(x + 23, 33, i + 6, 8.5, GREY, bold=True, align="middle")
        for j, k in enumerate(("C-3-2", "C-4-2")):
            y = 41 + 31 * j
            if i == 0:
                image.text(0, y + 15, k, 9, INK, bold=True)
            direct = not j or i == 5
            image.rect(x, y, 46, 22, (FIRE if j else LIGHT) if direct else PALE)
            image.text(
                x + 23,
                y + 14.1,
                "Read" if direct else "Reuse",
                8.3,
                (HOT if j else TEAL) if direct else BLUE,
                bold=True,
                align="middle",
            )
    image.line(119, 109, 405, 109, BLUE, 0.8)
    image.line(119, 104, 119, 109, BLUE, 0.8)
    image.line(405, 104, 405, 109, BLUE, 0.8)
    image.text(262, 122, "Five readings cover both jobs", 8.4, BLUE, bold=True, align="middle")
    image.text(442, 114, "Two", 8.4, HOT, align="middle", bold=True)
    image.text(442, 124, "readings", 8.4, HOT, align="middle", bold=True)
    image.text(
        0,
        145,
        "Seven simulated contrasts    /    21 reset trajectories    /    2 mΩ allowed between replicas",
        8.3,
        GREY,
    )
    return image


def render(path, svg=False):
    fonts()
    raw = (ROOT / "paper/Transfer.md").read_text()
    parts = re.split(r"^## ", raw, flags=re.MULTILINE)
    require(len(parts) == 8, "Unexpected section count")
    figures = {
        "replica": pair(),
        "pricecurve": prices(),
        "historymargin": history(),
        "sharedpanel": allocation(),
    }
    if svg:
        for key, pic in figures.items():
            pic.svg(key)
    pdf = Canvas(str(path), pagesize=(W, HEIGHT), invariant=1, pageCompression=1)
    pdf.setTitle("Fork | When can two designs share a measurement?")
    pdf.setAuthor("Fork contributors")
    pdf.setSubject("Residual resistance, measurement transfer and the cost of evidence")
    for num, section in enumerate(parts):
        draw(pdf, section.strip(), figures, num, len(parts), True, companion=True)
    pdf.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New file for the companion report")
    parser.add_argument("--svg", action="store_true", help="Regenerate the four repository figures")
    a = parser.parse_args()
    require(not a.out.exists() and not a.out.is_symlink(), "Specify a new report path")
    render(a.out, a.svg)

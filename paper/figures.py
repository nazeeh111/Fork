"""Original, data-driven vector figures. One geometry for PDF and standalone SVG."""

from __future__ import annotations

import json
from fractions import Fraction as Q
from html import escape
from itertools import pairwise
from math import log10
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
WIDTH = 490
INK = "#142C3C"
TEXT = "#203947"
PALE = "#E8EFF2"
GREY = "#496171"
GRID = "#D0DDE2"
TEAL = "#006B62"
LIGHT = "#DCEEE9"
HOT = "#B4381C"
FIRE = "#F9E6DD"
BLUE = "#26598A"
GOLD = "#8C5714"
PAPER = "#FFFFFF"


def get(name):
    return json.loads((ROOT / name).read_text())


class Drawing:
    """Top-down points. Geometry is also exported to accessible standalone SVG."""

    def __init__(self, h, title):
        self.height = h
        self.title = title
        self.cmd = []

    def text(self, x, y, s, size=9, color=INK, *, bold=False, align="start", mono=False):
        self.cmd.append(("text", x, y, str(s), size, color, bold, align, mono))

    def line(self, x, y, u, v, color=GRID, width=1, dash=False):
        self.cmd.append(("line", x, y, u, v, color, width, dash))

    def rect(self, x, y, w, h, color):
        self.cmd.append(("rect", x, y, w, h, color))

    def dot(self, x, y, r, color):
        self.cmd.append(("dot", x, y, r, color))

    def path(self, points, color, width=1):
        for (x, y), (u, v) in pairwise(points):
            self.line(x, y, u, v, color, width)

    def description(self, n, title):
        self.text(0, 13, "FIG. " + n, 8, TEAL, bold=True, mono=True)
        self.text(53, 13, title, 10, INK, bold=True)

    def svg(self, name):
        h = self.height
        rows = [
            f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {WIDTH} {h}" width="{2 * WIDTH}" height="{2 * h}">',
            f"<title>{escape(self.title)}</title>",
            f'<rect width="{WIDTH}" height="{h}" fill="white"/>',
        ]
        for k, *args in self.cmd:
            if k == "text":
                x, y, s, z, c, b, a, m = args
                family = "DejaVu Sans Mono, monospace" if m else "DejaVu Sans, sans-serif"
                rows.append(
                    f'<text x="{x:.3f}" y="{y:.3f}" font-family="{family}" font-size="{z}" fill="{c}" font-weight="{700 if b else 400}" text-anchor="{a}">{escape(s)}</text>'
                )
            elif k == "line":
                x, y, u, v, c, w, d = args
                dash = ' stroke-dasharray="3 2"' if d else ""
                rows.append(
                    f'<path d="M{x:.3f} {y:.3f} L{u:.3f} {v:.3f}" fill="none" stroke="{c}" stroke-width="{w}"{dash}/>'
                )
            elif k == "dot":
                x, y, r, c = args
                rows.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" fill="{c}" r="{r}"/>')
            elif k == "rect":
                x, y, w, h, c = args
                rows.append(
                    f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{c}"/>'
                )
        rows += ["</svg>", ""]
        (ROOT / "assets" / (name + ".svg")).write_text("\n".join(rows))

    def pdf(self, canvas, left, top):
        from reportlab.lib.colors import HexColor

        canvas.saveState()
        for k, *args in self.cmd:
            canvas.setDash()
            if k == "text":
                x, y, s, z, c, b, a, m = args
                canvas.setFillColor(HexColor(c))
                face = "Code" if m else "LabelBold" if b else "Label"
                canvas.setFont(face, z)
                func = {
                    "middle": canvas.drawCentredString,
                    "end": canvas.drawRightString,
                    "start": canvas.drawString,
                }[a]
                func(left + x, top - y, s)
            elif k == "line":
                x, y, u, v, c, w, d = args
                canvas.setStrokeColor(HexColor(c))
                canvas.setLineWidth(w)
                if d:
                    canvas.setDash(3, 2)
                canvas.line(left + x, top - y, left + u, top - v)
            elif k == "dot":
                x, y, r, c = args
                canvas.setFillColor(HexColor(c))
                canvas.circle(left + x, top - y, r, stroke=0, fill=1)
            elif k == "rect":
                x, y, w, h, c = args
                canvas.setFillColor(HexColor(c))
                canvas.rect(left + x, top - y - h, w, h, stroke=0, fill=1)
        canvas.restoreState()


def incident():
    v = get("results/escape/summary.json")
    n = get("results/escape/original.json")["result"]["claim"]
    y = float(Q(v["terminal_mW"]))
    t = float(Q(n["limit"]))
    lower, upper = map(float, n["outer"])
    lo, hi = (float(Q(v["steps"][-1][key])) for key in ("lower", "upper"))
    g = Drawing(167, "Two paid measurements overturn a simulated release on board 07")
    g.description("01", "A simulated failure that passed the original model")

    def x(z):
        return 106 + (z - 130) * 2.8

    for tick in [140, 160, 180, 200, 220, 240, 260]:
        u = x(tick)
        g.line(u, 39, u, 125, GRID, 0.6)
        g.text(u, 137, tick, 8, GREY, align="middle")
    g.line(x(t), 33, x(t), 126, HOT, 1.0, True)
    g.text(x(t), 29, "230 mW limit", 8, HOT, bold=True, align="middle")
    g.text(0, 59, "Pilot model", 9, INK, bold=True)
    g.text(0, 105, "Direct readings", 9, INK, bold=True)
    g.rect(x(lower), 49, x(upper) - x(lower), 13, TEAL)
    g.rect(x(lo), 95, x(hi) - x(lo), 13, HOT)
    g.text(x(upper) + 7, 59, f"{lower:.1f} to {upper:.1f} mW", 8.6, TEAL, bold=True)
    g.text(x(t) - 10, 104, f"{lo:.1f} to {hi:.1f} mW", 8.6, HOT, bold=True, align="end")
    g.line(x(y), 71, x(y), 111, INK, 1.1)
    g.dot(x(y), 101.5, 2.6, INK)
    g.rect(x(y) - 79, 69, 72, 12, PAPER)
    g.text(x(y) - 8, 78, f"ngspice {y:.2f}", 8.3, INK, align="end")
    g.text(
        0,
        157,
        "Board 07    /    Two-tone loss in mW    /    Both loaded frequencies purchased    /    12 credits",
        8,
        GREY,
    )
    return g


def internal():
    p = get("results/rail/hidden/pair.json")
    first, second = (float(p[k + "_mVrms"][0]) for k in ("first", "second"))
    g = Drawing(
        115,
        "Two realizations agree at eight measured terminal frequencies while the internal voltage differs.",
    )
    g.description("02", "Same terminal observations, different voltage across L1")
    for t in (0, 100, 200, 300, 400, 500):
        g.line(77 + 0.64 * t, 28, 77 + 0.64 * t, 81, GRID, 0.6)
        g.text(77 + 0.64 * t, 92, t, 7.7, GREY, align="middle")
    for n, value, c, y in [("First", first, TEAL, 35), ("Second", second, HOT, 63)]:
        g.text(0, y + 8, n, 8.7, INK, bold=True)
        g.rect(77, y, 0.64 * value, 10, c)
        g.text(83 + 0.64 * value, y + 8, f"{value:.2f} mV", 8.2, c, bold=True)
    g.line(397, 24, 397, 81, INK, 1, True)
    g.text(
        0,
        110,
        "Simulated ideal network    /    2 A RMS at 80 kHz    /    Eight matched tones    /    Limit 500 mV",
        8,
        GREY,
    )
    return g


def price_curve():
    d = get("results/contact/frontier.json")
    g = Drawing(179, "Optimal worst-case test cost versus bounded additional passive impedance")
    g.description("03", "A small change in allowed impedance can switch the test")

    def x(t):
        return 36 + 430 * t / 0.21

    def y(c):
        return 137 - 8.3 * c

    for level in [0, 3, 6, 9, 12]:
        g.line(36, y(level), 466, y(level), GRID, 0.6)
        g.text(27, y(level) + 3, level, 8, GREY, align="end")
    for tick in [0, 0.05, 0.1, 0.15, 0.2]:
        g.text(x(tick), 151, f"{tick:.2f}", 8, GREY, align="middle")
    cost = None
    for i, row in enumerate(d["stages"]):
        a = 0 if row["after"] is None else float(Q(row["after"]))
        b = 0.21 if row["through"] == "infinite" else float(Q(row["through"]))
        c = row["minimum"]
        if cost is not None:
            g.line(x(a), y(c), x(a), y(cost), TEAL, 0.7, True)
            g.dot(x(a), y(c), 2.5, TEAL)
            g.dot(x(a), y(c), 1.4, PAPER)
        g.line(x(a) + 2, y(c), x(b), y(c), TEAL, 2.4)
        if i < 4:
            g.dot(x(b), y(c), 2.2, TEAL)
        if i:
            g.text(
                (x(a) + x(b)) / 2, y(c) - 6, f"{c} credits", 8.3, TEAL, bold=True, align="middle"
            )
        else:
            g.line(x(a) + 3, y(c) - 3, 64, 88, INK, 0.6)
            g.text(67, 87, "1 credit", 8, INK)
        cost = c
    g.dot(36, y(1), 2.3, TEAL)
    g.text(36, 169, "Additional component allowance in mΩ", 8, INK, bold=True)
    g.text(468, 169, "● endpoint included     ○ endpoint excluded", 7.8, GREY, align="end")
    return g


def order():
    from tools.octaves import proof

    g = Drawing(
        137, "The order of the model controls the largest extra loss that can be recovered."
    )
    g.description("04", "Extra loss in a family of octave tests, Q = 40")
    for i, m in enumerate([2, 4, 8, 12, 16]):
        p = proof(m, 40)["certificate"]
        a = float(Q(p["one_tank_upper_mW"]))
        b = float(Q(p["n_tank_lower_mW"]))
        x = 55 + i * 91
        g.rect(x, 105 - 4.3 * a, 12, 4.3 * a, BLUE)
        g.rect(x + 14, 105 - 4.3 * b, 12, 4.3 * b, HOT)
        g.text(x + 20, 100 - 4.3 * b, f"{b:.2f}", 7.5, HOT, bold=True, align="middle")
        g.text(x + 12, 117, str(m), 8.1, INK, align="middle")
    g.line(30, 105, 472, 105, GREY, 0.65)
    for v in [0, 8, 16]:
        g.text(23, 108 - 4.3 * v, str(v), 7.5, GREY, align="end")
    g.text(4, 132, "Tones", 7.4, GREY)
    for col, start, lab in [
        (BLUE, 80, "One tank, upper bound"),
        (HOT, 251, "One per tone, lower bound"),
    ]:
        g.rect(start, 125, 8, 6, col)
        g.text(start + 12, 131, lab, 7.8, INK)
    g.text(5, 25, "mW", 7.4, GREY)
    return g


def discrepancy():
    g = Drawing(
        181, "Incompatible full sweeps versus minimum uniform error radius under two nested models."
    )
    g.description("05", "Minimum uniform discrepancy on 71 complete 41-point sweeps")
    rows = {}
    for k in ("base", "lead"):
        rows[k] = {
            r["run"]: sum(map(float, r["distance"])) / 2
            for r in get("results/spectrum/assessment-" + k + ".json")["rows"]
        }
    order = sorted(rows["base"], key=rows["base"].get)
    upper = max(0.8, max(rows["base"].values()) * 1.03)

    def x(i):
        return 47 + i * 5.93

    def y(z):
        return 138 - 104 * z / upper

    for tick in [0, 0.2, 0.4, 0.6, 0.8, 1, 1.2]:
        if tick <= upper:
            g.line(43, y(tick), 468, y(tick), GRID, 0.6)
            g.text(35, y(tick) + 2, f"{tick:.1f}", 8, GREY, align="end")
    for i, k in enumerate(order):
        g.line(x(i), y(rows["lead"][k]), x(i), y(rows["base"][k]), GRID, 1)
        for j, c in (("base", HOT), ("lead", TEAL)):
            g.dot(x(i), y(rows[j][k]), 1.8, c)
    g.line(42, y(0.32), 468, y(0.32), INK, 1, True)
    g.text(52, y(0.32) - 6, "0.32 mΩ assumption", 7.6, INK, bold=True)
    g.text(5, 29, "mΩ", 8, GREY)
    g.text(46, 152, "Sweeps ordered by original discrepancy", 8, GREY)
    for col, start, lab in [
        (HOT, 45, "RC and lead L"),
        (TEAL, 178, "Also allow parallel RL modes"),
    ]:
        g.dot(start, 167, 2.35, col)
        g.text(start + 7, 170, lab, 8.2, INK)
    return g


def scaling():
    g = Drawing(
        173, "Process CPU time on the constructed octave workloads. Three runs per setting."
    )
    g.description("06", "Cost of a generic search and its separate rational replay")
    cols = [(2, 1), (4, 3), (8, 7), (12, 11), (16, 15), (20, 19), (24, 23)]

    def x(i):
        return 58 + i * 61

    def y(v):
        return 133 - log10(v) * 22.4

    for tick in [1, 10, 100, 1000, 10000]:
        g.line(51, y(tick), 441, y(tick), GRID, 0.6)
        g.text(42, y(tick) + 2, f"{tick:,}", 7.6, GREY, align="end")
    g.text(13, 29, "ms", 7.8, GREY)
    for i, (n, _) in enumerate(cols):
        g.text(x(i), 145, str(n), 7.7, GREY, align="middle")
    for grid, what, c, label, start in [
        (None, "solver_and_seal_cpu_ms", TEAL, "Aligned search", 35),
        (None, "checker_cpu_ms", BLUE, "Aligned check", 185),
        (5, "solver_and_seal_cpu_ms", HOT, "Five intervals", 333),
    ]:
        points = []
        for i, (n, a) in enumerate(cols):
            path = ROOT / "results/scaling" / f"{n:02}-{grid or a:02}.json"
            sample = json.loads(path.read_text())
            ms = median(float(q[what]) for q in sample["timings"])
            points.append((x(i), y(ms)))
        g.path(points, c, 1.4)
        for u, v in points:
            g.dot(u, v, 2.3, c)
        g.line(start, 161, start + 13, 161, c, 1.5)
        g.dot(start + 6, 161, 2.1, c)
        g.text(start + 19, 164, label, 7.9, INK)
    g.text(478, 145, "Tones", 7.3, GREY, align="end")
    return g


def cold_pulses():
    d = get("results/pulse/score.json")["results"]["5"]
    g = Drawing(196, "Recorded later voltage against pilot voltage, 112 cold pulses")
    g.description("07", "Every missed violation had an early reading near the floor")

    def x(t):
        return 35 + 310 * (t - 2450) / 1550

    def y(t):
        return 159 - 126 * (t - 2450) / 1550

    g.rect(x(3190), 33, x(3310) - x(3190), 126, FIRE)
    for mark in (2500, 2800, 3200, 3600, 4000):
        v = mark / 1000
        g.line(x(mark), 33, x(mark), 159, GRID, 0.5)
        g.line(35, y(mark), 345, y(mark), GRID, 0.5)
        g.text(x(mark), 171, f"{v:.1f}", 7.7, GREY, align="middle")
        g.text(28, y(mark) + 2.9, f"{v:.1f}", 7.7, GREY, align="end")
    g.line(35, y(3200), 345, y(3200), HOT, 0.85, True)
    g.text(35, 26, "8 s endpoint   /   V", 7.7, GREY)
    g.text(190, 187, "0.5 s pilot voltage   /   V", 8, GREY, align="middle")
    ordered = []
    for row in d["cases"]:
        target = row["endpoint"]["mv"]
        if target is None:
            continue
        pilot = float(Q(row["pilot"]["pilot_mv"]))
        value = float(Q(target))
        a = next(iter(row["weights"]["Fork"]))
        sign = row["predictions"][a]["status"]
        group = 0 if sign in ("verified", "falsified") else (2 if value < 3200 else 1)
        ordered.append((group, pilot, value))
    assert len(ordered) == 112 and sum(a == 2 for a, _, _ in ordered) == 13
    for i, u, v in sorted(ordered):
        if i == 2:
            g.dot(x(u), y(v), 3.35, PAPER)
        g.dot(x(u), y(v), [2.1, 2.45, 2.62][i], [TEAL, GREY, HOT][i])
    for i, (label, color) in enumerate(
        [("79 correct", TEAL), ("20 open, above", GREY), ("13 open, below", HOT)]
    ):
        g.dot(365, 51 + 18 * i, 2.6, color)
        g.text(374, 54 + 18 * i, label, 8.35, color, bold=True)
    g.line(361, 101, 488, 101, GRID, 0.7)
    g.text(361, 117, "3.2 V decision floor", 8.3, INK, bold=True)
    g.text(361, 132, "25 short pulses have", 8, GREY)
    g.text(361, 144, "no later voltage.", 8, GREY)
    g.text(361, 160, "One test article.", 8, GREY)
    return g


def traces():
    t = get("results/stream/replay/ngspice.json")
    model = get("results/stream/model.json")
    a, b = map(lambda x: float(Q(x)) / 1000, model["document"]["result"]["bracket_ms"])
    rest = float(Q(model["spec"]["rest_mv"]))
    g = Drawing(194, "Voltage transients of two networks with one common bounded-error transcript")
    g.description("08", "Two simulated networks that a continuous sensor cannot separate early")

    def x(time):
        return 38 + 379 * (time - 0.5) / 7.5

    def y(v):
        return 153 - 115 * (v - 3080) / 380

    g.rect(x(0.5), 37, x(a) - x(0.5), 117, LIGHT)
    for k in (3100, 3200, 3300, 3400):
        g.line(38, y(k), 417, y(k), HOT if k == 3200 else GRID, 0.7, k == 3200)
        g.text(31, y(k) + 2.6, k, 7.6, GREY, align="end")
    for k in (0.5, 2, 4, 6, 8):
        g.line(x(k), 37, x(k), 153, GRID, 0.45)
        g.text(x(k), 166, str(k), 7.6, GREY, align="middle")
    g.text(37, 29, "Nominal voltage   /   mV", 7.7, GREY)
    g.line(x(a), 37, x(a), 154, TEAL, 1.1, True)
    g.text(x(a) + 5, 48, "Indistinguishable through 3.1015625 s", 8, TEAL, bold=True)
    g.text(383, y(3200) - 5, "floor", 7.5, HOT)
    for key, c, label, dy in (("passing", TEAL, "3295 mV", -2), ("failing", HOT, "3105 mV", 2)):
        pts = [
            (x(float(time)), y(rest - float(w)))
            for time, w in zip(t["times_s"], t["worlds"][key]["drop_mv"], strict=True)
        ]
        g.path([*pts[::6], pts[-1]], c, 1.56)
        g.dot(*pts[-1], 2.5, c)
        g.text(425, pts[-1][1] + dy + 2, label, 8.2, c, bold=True)
    g.text(38, 183, "Time after onset   /   s", 8, GREY)
    g.text(
        487, 183, f"Two samples suffice by {b:g} s under the model", 8, INK, bold=True, align="end"
    )
    return g


def windows():
    group = get("results/stream/summary.json")["pilots"]
    card = get("results/clock/assignments.json")["assignments"]
    codes = get("results/digital/summary.json")["rows"]
    follow = get("results/code-tree/summary.json")["paths"]
    group.sort(key=lambda r: (Q(r["through_ms"]), r["key"]))

    def x(k):
        return 35 + 8.20 * k

    def y(ms):
        return 157 - 106 * (ms - 1000) / 4150

    g = Drawing(196, "Continuous lower and upper times and clocked readout deadlines for 55 pilots")
    g.description("09", "A coarser instrument sometimes changes the earliest sufficient time")
    for k in range(1, 6):
        g.line(30, y(1000 * k), 485, y(1000 * k), GRID, 0.58)
        g.text(22, y(1000 * k) + 2.5, f"{k} s", 7.6, GREY, align="end")
    for _j, (label, color, at) in enumerate(
        [
            ("Continuous bracket", INK, 31),
            ("500 ms clock", TEAL, 182),
            ("Extra wait at 1 mV", HOT, 319),
        ]
    ):
        g.line(at, 32, at + 14, 32, color, 2)
        g.text(at + 20, 35, label, 8.3, color, bold=True)
    count = 0
    for i, t in enumerate(group):
        k = t["key"]
        d = 500 * card[k]["by"]
        lo, hi = (float(Q(t[s])) for s in ("through_ms", "by_ms"))
        h = 500 * follow[k]["tick"] if k in follow else d + 500 * codes[k]["maximum_delay_ticks"]
        assert lo < hi <= d <= h
        g.line(x(i), y(hi), x(i), y(d), GRID, 1.2)
        g.line(x(i), y(lo), x(i), y(hi), INK, 2.85)
        g.dot(x(i), y(hi), 1.06, INK)
        g.dot(x(i), y(d), 1.9, TEAL)
        if h > d:
            g.line(x(i), y(d) - 2, x(i), y(h), HOT, 1.0)
            g.dot(x(i), y(h), 2.0, HOT)
            count += 1
    assert len(group) == 55 and count == 11
    g.text(
        31, 174, "55 pilots ordered by lower bound   /   Elapsed time from pulse onset", 7.8, GREY
    )
    g.text(
        31,
        188,
        "Each red endpoint requires another half-second even with every earlier code.",
        8.3,
        INK,
        bold=True,
    )
    return g


def plane():
    g = Drawing(
        189, "A lattice separator and three physical counterexamples to smaller integer scores"
    )
    g.description("10", "Only integer sensor outputs lie on this grid")
    a = get("results/short/certificate.json")["proof"]
    s = get("results/short/spec.json")
    pair = get("results/code-tree/tn10-p13/tree.json")["proof"]["relaxed"]

    def value(atom, t):
        _, v, w = atom
        return Q(w) * sum(Q(v) ** j for j in range(t))

    def both(t):
        return float(Q(s["rest_mv"]) - sum(value(k, t) for world in pair for k in world) / 2)

    def x(v):
        return 51 + (v - 3331) * 33

    def y(v):
        return 147 - (v - 3293) * 25

    for code in range(3331, 3339):
        for z in range(3293, 3298):
            g.dot(x(code), y(z), 1.45, GRID)
        g.text(x(code), 160, str(code), 7.55, GREY, align="middle")
    for z in range(3293, 3298):
        g.text(34, y(z) + 2.4, str(z), 7.55, GREY, align="end")
    g.text(43, 31, "b   /   2.5 s voltage code", 7.85, GREY)
    g.text(163, 177, "a   /   1 s voltage code", 8, GREY, align="middle")
    g.line(x(3331), y((3331 + 3255.5) / 2), x(3338), y((3338 + 3255.5) / 2), BLUE, 1.3)
    for key, color in (("pass_words", TEAL), ("fail_words", HOT)):
        for p in a[key]:
            v, w = p["codes"]
            g.dot(x(v), y(w), 4.35, PAPER)
            g.dot(x(v), y(w), 3.2, color)
    u, v = x(both(2)), y(both(5))
    g.line(u - 3.3, v - 3.3, u + 3.3, v + 3.3, GOLD, 1.8)
    g.line(u - 3.3, v + 3.3, u + 3.3, v - 3.3, GOLD, 1.8)
    g.text(315, 42, "2b \u2212 a ≥ 3256", 12.6, BLUE, bold=True)
    for k, (label, color) in enumerate(
        [("Two clear pass examples", TEAL), ("One clear failure", HOT)]
    ):
        g.dot(319, 64 + 17 * k, 3.1, color)
        g.text(329, 67 + 17 * k, label, 8.1, color, bold=True)
    g.line(316, 95, 322, 101, GOLD, 1.5)
    g.line(316, 101, 322, 95, GOLD, 1.5)
    g.text(329, 101, "Common fractional report", 8.1, GOLD, bold=True)
    g.text(315, 123, "The blue line lies between", 8.1, GREY)
    g.text(315, 135, "consecutive integer scores.", 8.1, GREY)
    g.text(315, 150, "Any point between the margins", 8.1, GREY)
    g.text(315, 162, "can remain undecided.", 8.1, GREY)
    return g


def draw_all(complete=True):
    f = {
        "escape": incident(),
        "pulses": cold_pulses(),
        "stream": traces(),
        "latency": windows(),
        "lattice": plane(),
        "hidden": internal(),
        "curve": price_curve(),
        "order": order(),
        "discrepancy": discrepancy(),
    }
    if complete:
        f["scaling"] = scaling()
    from .extension import figures
    from .history_figures import diagrams as histories
    from .meter_figures import diagrams

    f.update(figures())
    f.update(diagrams())
    f.update(histories())
    for k, g in f.items():
        g.svg(k)
    return f

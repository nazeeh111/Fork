"""Data figures for charge scheduling, calibration prices and complementary drives."""

from __future__ import annotations

from fractions import Fraction as Q

from .figures import (
    BLUE,
    FIRE,
    GOLD,
    GREY,
    GRID,
    HOT,
    INK,
    LIGHT,
    PALE,
    PAPER,
    TEAL,
    TEXT,
    Drawing,
    get,
)


def values(a):
    return [float(Q(x)) for x in a]


def steps(g, x, y, width, a, color, pen=1.7):
    dx = width / len(a)
    pts = []
    for j, v in enumerate(a):
        pts.extend([(x + j * dx, y(v)), (x + (j + 1) * dx, y(v))])
    g.path(pts, color, pen)


def key(g, x, y, label, color):
    g.line(x, y - 3, x + 12, y - 3, color, 2)
    g.text(x + 17, y, label, 8, color, bold=True)


def burst():
    g = Drawing(
        209,
        "The conditional schedule retains 9,900 pC. A hidden series drop reverses the revised voltage decision.",
    )
    g.description("A", "The same charge under a 12 mV ceiling")
    import csv

    from .figures import ROOT

    with (ROOT / "examples/accelerator/load.csv").open(encoding="utf-8") as f:
        load = [int(d["current_ma"]) for d in csv.DictReader(f)]
    doc = get("results/accelerator/decision.json")["proof"]["price"]
    revised = values(doc["proof"]["schedule_ma"])
    r = get("results/accelerator/spice.json")["decks"]
    a, b = [values(r[k + "-revised"]["drop_mv"]) for k in ("linear", "knee")]
    g.text(0, 37, "LOAD CURRENT   /   mA", 8, GREY, bold=True, mono=True)
    g.text(253, 37, "REVISED DROP   /   mV", 8, GREY, bold=True, mono=True)
    for x, w, top, ticks in [(22, 202, 60, (0, 15, 30, 45, 60)), (274, 207, 16, (0, 4, 8, 12, 16))]:
        for t in ticks:
            v = 155 - 102 * t / top
            g.line(x, v, x + w, v, GRID, 0.5)
            g.text(x - 6, v + 2.5, str(t), 7.4, GREY, mono=True, align="end")
        for i in (1, 3, 6, 9, 12):
            g.text(x + w * (i - 0.5) / 12, 167, str(i), 7, GREY, align="middle", mono=True)
    steps(g, 22, lambda u: 155 - u * 102 / 60, 202, load, INK)
    steps(g, 22, lambda u: 155 - u * 102 / 60, 202, revised, TEAL, 2.4)
    g.text(126, 61, f"{max(load)}", 8, INK, bold=True)
    g.text(163, 123, f"{max(revised):.0f}", 8, TEAL, bold=True)
    g.line(274, 78.5, 481, 78.5, INK, 0.9, True)
    g.text(480, 73, "limit", 7.2, INK, bold=True, align="end")
    for data, col in [(b, HOT), (a, TEAL)]:
        steps(g, 274, lambda u: 155 - u * 102 / 16, 207, data, col, 1.9)
        idx = data.index(max(data))
        g.dot(274 + 207 * (idx + 0.5) / 12, 155 - max(data) * 102 / 16, 2.8, col)
    key(g, 22, 184, "Proposed", INK)
    key(g, 111, 184, "Rescheduled", TEAL)
    key(g, 274, 184, "Linear core", TEAL)
    key(g, 369, 184, "Hidden element", HOT)
    g.text(
        0,
        204,
        "Simulation    /    One 100 ns slot per step. Both loads deliver 9,900 pC by slot 10.",
        8,
        GREY,
    )
    return g


def chambers():
    g = Drawing(
        218,
        "Two voltage samples support passive ports whose proposed peaks are near 5.48 and 70.35 millivolts.",
    )
    g.description("B", "The same evidence permits two different peak drops")
    d = get("examples/transient/peak/proof.json")["result"]

    def x(i):
        return 38 + (i - 1) * 34.5

    def y(v):
        return 137 - 1.33 * v

    for i in (-20, 0, 20, 40, 60):
        g.line(32, y(i), 431, y(i), GRID, 0.6)
        g.text(26, y(i) + 3, i, 7.3, GREY, align="end", mono=True)
    g.text(0, 33, "mV", 7.7, GREY, mono=True)
    for j in range(1, 13):
        g.text(x(j), 180, j, 7.5, GREY, align="middle", mono=True)
    g.line(32, y(20), 431, y(20), GOLD, 1, True)
    g.text(439, y(20) + 3, "limit", 8, GOLD, bold=True)
    for label, color in [("light_mv", TEAL), ("heavy_mv", HOT)]:
        v = values(d[label])
        pts = [(x(j + 1), y(a)) for j, a in enumerate(v)]
        g.path(pts, color, 1.55)
        for px, py in pts:
            g.dot(px, py, 2.5, color)
        g.text(439, y(max(v)) + 3, f"{max(v):.2f}", 8.5, color, mono=True, bold=True)
    key(g, 30, 199, "Low-peak model", TEAL)
    key(g, 172, 199, "High-peak model", HOT)
    g.text(486, 199, "100 ns slots", 8, GREY, mono=True, align="end")
    g.text(
        0,
        215,
        "Each point is a slot mean on the proposed load. Lines connect samples for readability.",
        8,
        GREY,
    )
    return g


def exposure():
    g = Drawing(
        211,
        "A supply tested below 15.03 mA can leave at least 500 pC of work unfinished at the ninth slot.",
    )
    g.description("C", "The cost proof is a missed deadline")
    p = get("results/accelerator/decision.json")["proof"]["price"]
    pr = p["proof"]
    safe = values(pr["schedule_ma"])
    ceiling = pr["predecessor"]["upper"]
    from itertools import accumulate

    better = list(accumulate(safe))

    def y(u):
        return 164 - u * 1.2

    def x(j):
        return 31 + j * 34.2

    for unit in (0, 25, 50, 75, 100):
        g.line(31, y(unit), 343, y(unit), GRID, 0.6)
        g.text(25, y(unit) + 3, f"{unit / 10:g}", 7.4, GREY, align="end", mono=True)
    g.text(1, 30, "nC", 7.8, GREY, mono=True)
    for i in range(1, 10):
        g.text(x(i), 177, i, 7.3, GREY, mono=True, align="middle")
    for seq, col in ((ceiling, HOT), (better[:9], TEAL)):
        pts = [(x(i), y(t)) for i, t in enumerate([0, *seq])]
        g.path(pts, col, 1.6)
        for a, b in pts:
            g.dot(a, b, 2.4, col)
    g.line(x(9), y(97), 363, 44, TEAL, 0.9)
    g.text(367, 45, "9.7 nC due", 9, TEAL, bold=True)
    g.line(x(9), y(92), 363, 68, HOT, 0.9)
    g.text(367, 71, "9.2 nC at most", 9, HOT, bold=True)
    g.rect(361, 93, 127, 64, LIGHT)
    g.text(370, 108, "LEAST COMMAND", 7.6, TEAL, bold=True, mono=True)
    g.text(370, 130, "15.1 mA", 17, INK, bold=True)
    g.text(370, 147, "0.1 mA command grid", 7.9, TEXT)
    key(g, 12, 198, "Cumulative charge under a smaller range", HOT)
    key(g, 278, 198, "Proposed contingent schedule", TEAL)
    return g


def prices():
    g = Drawing(
        225,
        "Grid prices for sixteen workloads on four simulated power paths. Ringing results are a later extension.",
    )
    g.description("D", "Minimum command in mA for each external load shape")
    registry = get("results/current/issued.json")["decisions"]
    new = get("results/ringing/summary.json")["outcomes"]
    for col, name in enumerate(("ESP32-H2", "nRF52840", "5340 • 120 B", "5340 • 40 B")):
        left = 68 + col * 105.5
        g.text(left + 50, 36, name, 8.2, INK, bold=True, align="middle")
        for i in range(4):
            g.text(left + 12.2 + i * 25.3, 49, i + 1, 7.2, GREY, align="middle", mono=True)
    for i, device in enumerate("ABCD"):
        y = 56 + i * 26 + (6 if i == 3 else 0)
        g.text(0, y + 15, "Rail " + device + (" *" if i == 3 else ""), 8.6, INK, bold=True)
        for j in range(16):
            key = f"{device}-{j // 4 + 1}-{j % 4 + 1}"
            val = registry[key]["minimum_ma"] if i != 3 else new[key]["command_ma"]
            x = 68 + (j // 4) * 105.5 + (j % 4) * 25.3
            if val == "infinite":
                txt, col, bg = "no", HOT, FIRE
            elif val is None or Q(val) > 35:
                txt, col, bg = ">35", GREY, PALE
            else:
                amount = float(Q(val))
                txt = f"{amount:.1f}"
                col, bg = (PAPER, TEAL) if amount > 30 else (INK, LIGHT)
            g.rect(x, y, 24.2, 23, bg)
            g.text(x + 12.1, y + 14.3, txt, 7.6, col, align="middle", mono=True)
    g.line(0, 135, 488, 135)
    g.text(0, 186, "no", 8.6, HOT, bold=True, mono=True)
    g.text(20, 186, "No finite solution", 8, GREY)
    g.text(128, 186, ">35", 8.3, INK, mono=True, bold=True)
    g.text(153, 186, "Outside fixture range", 8, GREY)
    g.text(297, 186, "*  Ringing rail, post hoc extension", 8, BLUE, bold=True)
    g.text(
        0,
        207,
        "Columns within a device are the four recording quarters. Each proposal peaks at 50 mA.",
        8,
        GREY,
    )
    g.text(
        0,
        220,
        "Adapted from OpenThread Sleepy End Device current data by xaver-zak, CC BY-SA 4.0.",
        7.6,
        GREY,
    )
    return g


def yieldplot():
    g = Drawing(
        195, "Transport waits less on Samsung, while the early fixed rule dominates it on sodium."
    )
    g.description("E", "A good acquisition policy can change across devices")
    for j, (panel, question, title, choices, count, cap) in enumerate(
        [
            (
                "arts",
                "floor3650-e5",
                "Samsung 30Q",
                ("Transport", "Learned", "Index 3", "Index 9"),
                538,
                2048,
            ),
            (
                "sodium",
                "2500000-5000",
                "Sodium ion",
                ("Transport", "Forest", "Index 3", "D-opt"),
                80,
                392,
            ),
        ]
    ):
        data = get(f"results/{panel}/summary.json")["results"][question]["aggregate"]
        x = 0 if not j else 252
        g.text(x, 37, title, 9.5, INK, bold=True)
        g.text(x + 234, 37, "correct / wait", 7.7, GREY, align="end", mono=True)
        for i, k in enumerate(choices):
            row = data[k]["raw"]
            hit = int(row["correct"])
            delay = int(row["wait"])
            y = 58 + 25 * i
            g.text(x, y, k, 7.8, INK, bold=i == 0)
            g.rect(x + 64, y - 6.3, 99, 6.3, PALE)
            g.rect(x + 64, y - 6.3, 99 * delay / cap, 6.3, TEAL if not i else BLUE)
            g.text(x + 234, y, f"{hit} / {delay:,}", 8.2, TEXT, mono=True, align="end")
        g.text(x, 154, f"{count} endpoints   ·   bars scale to {cap:,} wait units", 7.5, GREY)
    g.line(0, 165, 490, 165)
    g.text(
        0,
        179,
        "Retrospective decisions. Time here means a recorded index, not elapsed seconds.",
        8,
        GREY,
    )
    g.text(
        0,
        191,
        "Samsung values adapted from ARTS-Lab, CC BY-SA 4.0. Sodium source by MaxMax-embedded.",
        7.4,
        GREY,
    )
    return g


def drive():
    g = Drawing(
        202,
        "Two legal signed 10 mA excitations recover work of a 40 mA design under the declared stationary contract.",
    )
    g.description("F", "Two low-peak drives recover a high-peak functional")
    x = get("examples/work/spec.json")["target"]
    tests = get("examples/work/certificate.json")["proof"]["batch"]
    for j, (name, signal) in enumerate(
        [("Design", x), ("Test 1", tests[0]["drive"]), ("Test 2", tests[1]["drive"])]
    ):
        col = HOT if j == 0 else TEAL
        mid = (67, 111, 143)[j]
        g.line(82, mid, 486, mid, GRID, 0.6)
        g.text(0, mid + 2, name, 8.6, INK, bold=True)
        g.text(76, mid + 2, f"{len(signal)}", 7.7, GREY, align="end", mono=True)
        for k, s in enumerate(values(signal)):
            if s:
                g.line(83 + 2.04 * k, mid, 83 + 2.04 * k, mid - 9 * s, col, 1.6)
        if not j:
            g.text(211, 50, "40 mA requested", 9, HOT, bold=True)
            g.text(211, 66, "A quarter-scale replay leaves unused current range.", 8, GREY)
    g.text(
        0,
        173,
        "Slot amplitudes    /    Each acquisition has 196 slots. Report weights are both 1/8.",
        8,
        GREY,
    )
    g.text(
        0,
        191,
        "16-fold precision ratio at equal peak and time. The advantage vanishes at matched exposure and fixed error.",
        7.7,
        GREY,
    )
    return g


def seven():
    g = Drawing(
        194,
        "Exact test prices at eight distinct requested work margins including the nonbinary seven-block solution.",
    )
    g.description("G", "The price rises as the two clear classes approach")
    rows = get("results/work/prices.json")["prices"]
    for i, d in enumerate(rows):
        value = d["exact"]
        x = 54 + i * 54.5
        col = TEAL if i == 3 else BLUE
        if value == "infinite":
            g.rect(x - 17, 43, 34, 93, FIRE)
            g.text(x, 90, "none", 8, HOT, bold=True, align="middle")
        else:
            h = 95 * value / 532
            g.rect(x - 14, 136 - h, 28, h, col)
            g.text(x, 130 - h, value, 8, col, mono=True, bold=True, align="middle")
        g.text(x, 151, d["guard_pj"], 8, INK, mono=True, align="middle")
    g.line(31, 136, 467, 136, INK, 0.7)
    g.text(1, 34, "slots", 7.6, GREY)
    g.text(1, 151, "pJ", 8, GREY)
    g.text(
        0,
        177,
        "A 3 pJ margin needs 244 charged slots, including two resets of ten slots each.",
        8.6,
        TEAL,
        bold=True,
    )
    g.text(
        0,
        191,
        "At 1 pJ, no number of permitted tests can guarantee separation. Margins are discrete study points.",
        7.7,
        GREY,
    )
    return g


def figures():
    return dict(
        burst=burst(),
        chambers=chambers(),
        exposure=exposure(),
        prices=prices(),
        yieldplot=yieldplot(),
        drive=drive(),
        seven=seven(),
    )

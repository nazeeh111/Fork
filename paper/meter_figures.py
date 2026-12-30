"""Analytic constructions and a verified price curve for the meter study."""

from __future__ import annotations

from fractions import Fraction as Q

from .figures import BLUE, FIRE, GREY, GRID, HOT, INK, LIGHT, PAPER, TEAL, Drawing, get


def pair():
    d = get("results/dual-range/decision.json")["result"]
    small, large = [
        float(Q(o["response_ma_mv"][-1][-1]) - Q(o["response_ma_mv"][-1][0]))
        for o in d["opponents"]
    ]
    g = Drawing(
        199, "Small and wide instruments constrain different parts of the convex voltage curve."
    )
    g.description("M1", "The extra voltage a measurement can still hide")

    def x(a):
        return 30 + 105 * (a - 1)

    def y(a):
        return 153 - 174 * a

    for u in (0, 0.2, 0.4, 0.6):
        g.line(x(1), y(u), x(3), y(u), GRID, 0.65)
        g.text(x(1) - 6, y(u) + 2.6, f"{u:.1f}", 7.7, GREY, align="end", mono=True)
    for v in (1, 2, 3):
        g.line(x(v), y(0), x(v), y(0.64), GRID, 0.6)
        g.text(x(v), 165, str(v), 8, INK, mono=True, align="middle")
    g.text(0, 30, "EXCESS DROP   /   mV", 8, GREY, bold=True, mono=True)
    g.line(x(1), y(0), x(3), y(large), HOT, 1.5, True)
    g.path([(x(1), y(0)), (x(2), y(small)), (x(3), y(large))], TEAL, 2.1)
    for j, v, c in ((2, large / 2, HOT), (2, small, TEAL), (3, large, TEAL)):
        g.dot(x(j), y(v), 4.4, PAPER)
        g.dot(x(j), y(v), 2.9, c)
    g.text(125, 93, "0.29", 8.2, HOT, bold=True, align="end")
    g.text(121, 133, "0.08", 8.2, TEAL, bold=True, align="end")
    g.text(225, 45, "0.58", 8.2, TEAL, bold=True, align="end")
    g.text(135, 179, "Delivery in mA", 8, GREY, align="middle")
    g.line(267, 49, 285, 49, HOT, 1.5, True)
    g.text(292, 52, "Wide range alone", 9, HOT, bold=True)
    g.text(267, 69, "At 2 mA the job has only 0.10 mV of room.", 8.1, INK)
    g.text(267, 82, "The possible 0.29 mV defeats slot two.", 8.1, INK)
    g.line(267, 107, 285, 107, TEAL, 2.1)
    g.text(292, 110, "Both instruments", 9, TEAL, bold=True)
    g.text(267, 127, "The tighter 2 mA cap protects slot two.", 8.1, INK)
    g.text(267, 140, "The 3 mA cap protects slot one.", 8.1, INK)
    g.rect(267, 154, 223, 25, LIGHT)
    g.text(278, 170, "Combined cost    3 credits    /    single    9", 8.4, TEAL, bold=True)
    g.text(
        0,
        195,
        "Synthetic example. Curves bound the extra drop when the reports remain compatible with a linear port.",
        7.6,
        GREY,
    )
    return g


def scope():
    g = Drawing(
        180, "Two exact samples permit an interval of mean voltages even under a slew bound."
    )
    g.description("M2", "A flat pair of samples does not imply a flat voltage")
    x0 = 21

    def x(t):
        return x0 + t * 24

    def y(v):
        return 95 - 17 * (v - 1)

    knots = (0, 2, 5, 8, 10)
    for a in range(240):
        w = 1
        t = (a + 0.5) / 24
        r = min(abs(t - 2), abs(t - 8))
        g.rect(x0 + a, y(1 + r), w + 0.25, 34 * r, LIGHT)
    for v in (-2, 1, 4):
        g.text(x0 - 6, y(v) + 2.5, str(v), 8, GREY, align="end")
        g.line(x0, y(v), x(10), y(v), GRID, 0.65, True)
    for sign in (1, -1):
        g.path([(x(t), y(1 + sign * min(abs(t - 2), abs(t - 8)))) for t in knots], TEAL, 1.4)
    for t in knots:
        g.text(x(t), 160, str(t), 8, GREY, align="middle")
    for t in (2, 8):
        g.dot(x(t), y(1), 5, PAPER)
        g.dot(x(t), y(1), 3, INK)
    g.text(0, 31, "VOLTAGE   /   mV", 8, GREY, bold=True, mono=True)
    g.text(142, 174, "Time in ns", 8, GREY, align="middle")
    g.text(292, 51, "EXACT SAMPLES", 8, GREY, bold=True, mono=True)
    g.text(292, 68, "1 mV at 2 ns and 8 ns", 10, INK, bold=True)
    g.text(292, 85, "Slew bounded by 1 mV per ns", 8, GREY)
    g.text(292, 115, "POSSIBLE SLOT MEANS", 8, TEAL, bold=True, mono=True)
    g.text(292, 135, "\u22120.3 to 2.3 mV", 14, TEAL, bold=True)
    g.text(292, 151, "No voltage or clock error assumed.", 8, GREY)
    return g


def delays():
    result = get("results/accelerator/options.json")["result"]
    study = get("results/reset/latency.json")["groups"]["all"]
    g = Drawing(
        174, "The original deadline can be met with different instrument budgets as delay varies."
    )
    g.description("M3", "When another slot is worth more than a finer meter")
    g.text(0, 37, "ACCELERATOR   /   TEST COST", 8, GREY, mono=True, bold=True)
    g.text(273, 37, "96 JOBS   /   DELAY OF THREE", 8, GREY, mono=True, bold=True)
    for j, c in enumerate((0, 1, 2)):
        g.line(15, 130 - j * 35, 241, 130 - j * 35, GRID, 0.65)
        g.text(8, 132 - j * 35, c, 8, GREY, mono=True, align="end")
    for row in result["ranges"]:
        for d in range(row["first"], row["last"] + 1):
            amount = row["minimum_credits"]
            x = 18 + d * 22.4
            g.rect(
                x,
                130 - (amount * 35 if amount else 82),
                18,
                amount * 35 if amount else 82,
                FIRE if not amount else BLUE if amount == 2 else TEAL,
            )
            g.text(x + 9, 142, d, 7.8, INK, align="middle")
    g.text(49, 91, "none", 8.1, HOT, align="middle", bold=True)
    g.text(125, 160, "Maximum delay in slots", 8, GREY, align="middle")
    bands = [
        (study["3_available"], TEAL, "A plan exists"),
        (study["3_linear_core"], INK, "One linear core already blocks it"),
        (study["3_exposure"], HOT, "Guaranteed range too small"),
    ]
    x = 273
    for i, (n, color, label) in enumerate(bands):
        w = 211 * n / study["jobs"]
        g.rect(x, 52, w - 0.7, 19, color)
        x += w
        g.rect(273, 84 + 19 * i, 7, 7, color)
        g.text(289, 91 + 19 * i, label, 8.2, INK)
        g.text(483, 91 + 19 * i, n, 8.4, color, align="end", bold=True)
    g.text(273, 157, "At maximum deferral, one more job qualifies.", 8.2, TEAL, bold=True)
    return g


def diagrams():
    return dict(meterpair=pair(), rawbounds=scope(), costdelay=delays())

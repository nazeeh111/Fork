"""History-contrast protocol, mixed-mode witness and matched decisions."""

from __future__ import annotations

from fractions import Fraction as Q

from .figures import BLUE, FIRE, GREY, GRID, HOT, INK, LIGHT, PALE, PAPER, TEAL, Drawing, get


def sequence():
    z = get("examples/carryover/certificates.json")["fixture"]["result"]
    order = z["request"]
    g = Drawing(187, "Three reset drives. Subtraction isolates the history-dependent voltage.")
    g.description("H1", "One contrast requires three separate runs")
    for j, (label, seq) in enumerate(
        zip(("Combined", "Prefix only", "Read only"), order["arms_ma"], strict=True)
    ):
        top = 42 + 40 * j
        x = 92
        g.text(0, top + 11, label, 8.2, INK, bold=True)
        left = 0
        for k, val in enumerate(seq):
            current = float(Q(val))
            h = current * 6
            col = TEAL if k == 2 else BLUE
            g.rect(x, top + 18 - h, 50, h, LIGHT if k == 2 else PALE)
            g.line(x, top + 18 - left, x, top + 18 - h, col, 1.25)
            g.line(x, top + 18 - h, x + 50, top + 18 - h, col, 1.8)
            g.text(x + 25, top + 13 - h, str(val) + " mA", 7.2, col, align="middle", bold=True)
            left = h
            x += 50
        g.line(x, top + 18 - h, x, top + 18, TEAL, 1.25)
        g.line(92, top + 19, 242, top + 19, GRID, 0.65)
        g.text(261, top + 10, ["A", "B", "C"][j], 10, TEAL, bold=True)
    g.line(286, 29, 286, 152, GRID)
    g.text(302, 48, "Final-slot means", 8.7, GREY, bold=True)
    g.text(302, 71, "A \u2212 B \u2212 C", 16, INK, bold=True)
    g.text(302, 87, "Linear tail and static read cancel.", 8.1, GREY)
    g.rect(302, 103, 182, 39, LIGHT)
    g.text(311, 119, f"{int(Q(z['minimum_cost'])):,} pC total", 9.2, TEAL, bold=True)
    g.text(311, 132, "Two prefixes, two read holds", 7.8, TEAL)
    g.text(
        0,
        178,
        "Calculated minimum under the grid contract. Each hold lasts 1 µs. All three runs start at the same reset state.",
        7.6,
        GREY,
    )
    return g


def mixture():
    g = Drawing(
        216,
        "Two recovery tests cover every individual retention. A mixed state leaves both short of the target.",
    )
    g.description("H2", "A mixture lands where neither inexpensive test suffices")

    def x(a):
        return 145 + a * 16.7

    def y(b):
        return 106 - b * 18.3

    g.rect(x(-7), y(0), x(0) - x(-7), y(-4) - y(0), FIRE)
    for n in (-6, -3, 0, 3, 6):
        g.line(x(n), y(-4), x(n), y(4), GREY if n == 0 else GRID, 0.7 if n == 0 else 0.35)
        g.text(x(n), y(-4) + 11, str(n), 7.4, GREY, align="middle")
    for n in (-4, -2, 0, 2, 4):
        g.line(x(-7), y(n), x(7), y(n), GREY if n == 0 else GRID, 0.7 if n == 0 else 0.35)
        g.text(x(-7) - 7, y(n) + 2.4, str(n), 7.4, GREY, align="end")
    g.text(x(-7), 26, "Spaced test minus target", 7.7, GREY)
    g.text(x(0), 205, "Short test minus target", 7.9, GREY, align="middle")

    def gap(r):
        t = 8 + 8 * r + 8 * r * r
        return 15 - t, 3 + 24 * r - t

    z = get("examples/carryover/certificates.json")["probes"]["result"]["challenge"]["alternative"]
    modes = [(float(Q(r)), float(Q(m))) for r, m in z["retention_mass"]]
    left, right = modes[0][0], modes[1][0]
    points = [gap(left + (right - left) * k / 60) for k in range(61)]
    g.path([(x(a), y(b)) for a, b in points], TEAL, 2)
    a, b = points[0]
    c, d = points[-1]
    g.line(x(a), y(b), x(c), y(d), BLUE, 1.05, True)
    for u, v in [(a, b), (c, d)]:
        g.dot(x(u), y(v), 3.2, TEAL)
    ex, ey = (sum(m * gap(r)[i] for r, m in modes) for i in range(2))
    g.dot(x(ex), y(ey), 5, PAPER)
    g.dot(x(ex), y(ey), 3.7, HOT)
    g.text(42, 159, "Both miss", 8.1, HOT, bold=True)
    g.text(283, 43, "Single retention", 9, TEAL, bold=True)
    g.text(283, 57, "Every point on the green curve", 8.1, GREY)
    g.text(283, 69, "clears at least one test.", 8.1, GREY)
    g.text(283, 94, "Equal mixture of 0.1 and 0.9", 9, BLUE, bold=True)
    g.text(283, 108, "The midpoint falls in the red area.", 8.1, GREY)
    g.rect(283, 122, 202, 52, FIRE)
    g.text(294, 140, "15.28 required", 11, HOT, bold=True)
    g.text(294, 154, "Both exposures equal 15.", 8.2, INK)
    g.text(294, 166, "Each misses by 0.28 mA².", 8.2, INK)
    return g


def recovery():
    g = Drawing(
        197,
        "Follow-up measurements and releases among 55 prior refusals. Synthetic delayed response.",
    )
    g.description("H3", "The two optional policies reach the same 23 new releases")
    regular = get("results/carryover/revisit.json")["summary"]
    extended = get("results/carryover/opportunity.json")["summary"]
    g.text(0, 34, "Assumption and policy", 8, GREY, bold=True)
    g.text(168, 34, "Additional contrasts", 8, GREY, bold=True)
    g.text(478, 34, "Released", 8, GREY, align="end", bold=True)
    g.line(0, 41, 487, 41)
    for i, (model, extra, label) in enumerate(
        [
            ("ordered", False, "Ordered"),
            ("ordered", True, "Ordered + optional"),
            ("independent", False, "Independent"),
            ("independent", True, "Independent + optional"),
        ]
    ):
        h = regular[model]["earlier_refusals"]
        n = (extended if extra else regular)[model]["earlier_refusals"]
        color = TEAL if model == "ordered" else BLUE
        y = 54 + i * 23
        g.text(0, y + 8, label, 8.75, INK, bold=extra)
        first = h["additional"]
        count = n["contrasts"] if extra else first
        g.rect(168, y, 0.605 * first, 10, color)
        if extra:
            g.rect(168 + 0.605 * first, y, 0.605 * (count - first), 10, HOT)
        g.text(175 + 0.605 * count, y + 8, str(count), 8.6, color, bold=True)
        g.text(478, y + 8, str(n["verified"]), 9.3, color, align="end", bold=True)
    g.rect(0, 153, 8, 8, HOT)
    g.text(14, 160, "Extra attempts allowed after the worst-case service plan stops", 7.95, GREY)
    g.text(
        0,
        182,
        "Each contrast takes three trajectories. All 27 simulated violations were withheld. Workloads are reused.",
        7.65,
        GREY,
    )
    return g


def pair():
    """Compare two checked responses on previously paid and proposed holds."""
    from fork.predict import simulate, simulator

    model = get("examples/carryover/pair.json")
    x, small, large = simulate(model)
    band = Q(model["linear_through_ma"])
    order = get("examples/carryover/certificates.json")["followup"]["result"]["request"]
    history = tuple(map(Q, order["prefix_ma"]))
    sense = Q(order["read_ma"])
    next_y = [
        float(sense * tuple(simulator(model[name], band)((*history, sense)))[-1])
        for name in ("lower", "adverse")
    ]
    g = Drawing(
        217,
        "Two responses fit both earlier readings. On slot three one gives 3 mV and the other 8.07 mV.",
    )
    g.description("H4", "Two explanations fit the same measurements")
    g.text(1, 35, "PRIOR CONTRASTS    /    mV", 7.6, GREY, mono=True)
    g.text(207, 35, "REPEATED 3 mA HOLDS    /    mV", 7.6, GREY, mono=True)
    g.line(184, 29, 184, 158, GRID)
    for y, h, tag, fig in (
        (48, 45, "After 4 mA", "0 ± 0.04"),
        (103, 45, "After 4, 4, 2 mA", "1.65 ± 0.04"),
    ):
        g.rect(0, y, 165, h, PALE)
        g.text(9, y + 15, tag, 8.3, INK)
        g.text(9, y + 34, fig, 12, INK, bold=True)
        for z, c in [(130, TEAL), (145, HOT)]:
            g.dot(z, y + 29, 3.6, c)

    def yy(z):
        return 144 - 10.5 * float(z)

    def xx(i):
        return 224 + 51 * i

    for y in [0, 3, 6, 9]:
        g.line(xx(0), yy(y), xx(4), yy(y), GRID, 0.6)
        g.text(214, yy(y) + 2.9, str(y), 8.1, GREY, align="end")
    limit = Q(model["limit_mv"])
    g.line(xx(0), yy(limit), xx(4), yy(limit), INK, 0.9, True)
    g.text(433, yy(limit) + 1, "3.5 limit", 7.8, INK)
    g.line(xx(0), yy(3), xx(2), yy(3), INK, 2.6)
    for i in range(len(x)):
        g.text(xx(i) + 25, 157, str(i + 1), 8.1, GREY, align="middle")
    for v, c in ((large, HOT), (small, TEAL)):
        g.line(xx(2), yy(v[1]), xx(2), yy(v[2]), c, 2.1)
        for i in range(2, 4):
            g.line(xx(i), yy(v[i]), xx(i + 1), yy(v[i]), c, 2.1)
        g.dot(xx(4), yy(v[-1]), 3, c)
        g.text(433, yy(v[-1]) + (3 if c == HOT else 12), f"{float(v[-1]):g}", 9.2, c, bold=True)
    g.rect(0, 171, 490, 36, LIGHT)
    g.text(9, 186, "Next contrast", 9.1, TEAL, bold=True)
    g.text(9, 199, "Replay 3, 3, 3 mA and sense at 1 mA", 7.9, GREY)
    for n, c, label, pos in zip(
        next_y, (TEAL, HOT), ("Lower fit", "Adverse fit"), (247, 360), strict=True
    ):
        g.dot(pos, 189, 3.1, c)
        g.text(pos + 9, 185, label, 7.9, c)
        g.text(pos + 9, 199, f"{n:g} mV", 9.5, c, bold=True)
    return g


def diagrams():
    return dict(contrast=sequence(), mixture=mixture(), recovery=recovery(), counterexample=pair())

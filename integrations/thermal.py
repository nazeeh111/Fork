"""An apparatus adapter with no import from the verification kernel.

Ten-second sample clock. A thermal resistance distribution is driven by
an 8 W step. One mode with retention x has transient response 8*(1-x^j).
All channels are temperature rises over the baseline, in kelvin.
"""

from __future__ import annotations


def make():
    clock = (1, 2, 4, 8, 16, 24, 32)

    def key(t):
        return "rise" + str(t * 10)

    def polynomial(t):
        return [[8, *([0] * (t - 1)), -8], [1]]

    def group(name, stage, cap, span):
        return dict(
            id=name,
            stage=stage,
            cap=cap,
            span=span,
            response={key(t): polynomial(t) for t in clock},
        )

    plant = dict(
        kind="rational",
        channels=[key(t) for t in clock],
        blocks=[
            group("package", 0, "1.4", ["0.5", "0.85"]),
            group("enclosure", 1, "2.4", ["0.965", "0.998"]),
        ],
    )
    condition = "Constant junction heating from a 25 C equilibrium. Simulated 8 W step."
    design = dict(
        format="fork.design/1",
        id="compute-module",
        condition=condition,
        plant=plant,
        assumptions=[
            "Collocated heat and temperature. Positive lumped relaxation modes only.",
            "Constant thermal resistance, fixed fan state and 25 C ambient.",
            "Ten-second intervals with no timestamp error. The distribution of means is unchanged during each probe.",
        ],
    )
    claim = dict(
        format="fork.claim/1",
        kind="linear",
        offset=25,
        limit=36,
        unit="degC",
        resolution="1.1",
        weights={key(32): 1},
    )
    evidence = dict(
        format="fork.evidence/1",
        source="synthetic",
        condition=condition,
        reference="Generated package response with assumed readout uncertainty",
        trials=[],
        observations=[
            dict(channel=key(t), value=v, error="0.38")
            for t, v in [(1, 2), (2, "3.5"), (4, "5.46875")]
        ],
    )
    budget = dict(
        format="fork.budget/1",
        unit="seconds after pilot",
        limit=200,
        actions=[
            dict(
                id=f"hold-{10 * t}",
                cost=(10 * t - 40),
                permitted=t < 32,
                error={key(t): "0.15"},
                reason="Simulated time-truncated step" if t < 32 else "Reserved system target",
            )
            for t in clock[3:]
        ],
    )
    return dict(design=design, evidence=evidence, claim=claim, budget=budget)


def exact_demo():
    """An ideal telemetry code for a transient, with a large unobserved space.

    A reference controller reports either one late temperature, two separate
    rises, or a temporal difference. These three channels are linearly related.
    """
    x = make()
    plant = x["design"]["plant"]
    plant["channels"].append("delta")
    for block in plant["blocks"]:
        # delta = rise320 - rise160 = 8*(x^16 - x^32)
        block["response"]["delta"] = [[*([0] * 16), 8, *([0] * 15), -8], [1]]
    x["design"]["id"] = "ideal-thermal-telemetry"
    x["design"]["assumptions"].append(
        "Zero error is a mathematical limiting case. Telemetry prices are illustrative."
    )
    x["budget"] = dict(
        format="fork.budget/1",
        unit="telemetry credits",
        limit=8,
        actions=[
            dict(id=k, cost=c, error=channels, permitted=True, reason="Digital idealization only")
            for k, c, channels in [
                ("complete", 8, {"rise320": 0}),
                ("summary", 3, {"delta": 0}),
                ("early", 2, {"rise160": 0}),
                ("noisy", 1, {"rise320": "0.1"}),
                ("trend", 1, {"rise80": 0}),
            ]
        ],
    )
    return x

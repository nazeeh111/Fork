"""Prepare an unmeasured coupon template. Never fill in or infer a physical reading."""

from __future__ import annotations

from .cases import ROOT, export
from .tolerance import input_case


def main():
    case = input_case()
    design = case["design"]
    design["id"] = "coupon-REPLACE"
    design["condition"] = "REPLACE with asset fixture temperature current and run"
    design["assumptions"] = [
        "Proposed passive contact and common inductance class. Require prior characterization or a predeclared expanded model.",
        "Isolated unpowered coupon at a stable temperature and contact condition.",
        "The two currents define a hypothetical linear functional only.",
        "All numerical errors include calibration, drift and repeatability.",
    ]
    budget = case["budget"]
    budget["actions"] = [x for x in budget["actions"] if x["id"] not in ("sweep-a", "sweep-b")]
    for act in budget["actions"]:
        act.update(
            permitted=False,
            reason="Disabled until the independent operator approves this point and its cost",
        )
    spec = dict(
        format="fork.capture/1",
        encoding="csv",
        source="permissioned",
        tones=["low", "start", "high"],
        condition=design["condition"],
        reference="REPLACE with local protocol and raw file identifier",
        sha256=None,
        systematic_mohm=None,
        approval=dict(
            local_permission=None, quality_checked=False, calibration=None, raw_sha256=None
        ),
    )
    export(
        dict(design=design, budget=budget, claim=case["claim"], capture=spec),
        ROOT / "examples/coupon-template",
    )


if __name__ == "__main__":
    main()

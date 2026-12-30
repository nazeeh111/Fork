"""Five small work proofs that can be replayed directly from a source checkout."""

from __future__ import annotations

from fork.io import q, read, require
from fork.work_check import check, check_readout
from fork.work_stress import check as verify_stress


def report(get):
    def load(name):
        return get("work/" + name)

    spec, invoice = load("spec"), load("certificate")
    d = check(spec, invoice)
    lower = d["minimum_slots"]
    print("Finite input work     /     simulation only")
    print(f"  Proposed peak  {d['target_peak_ma']} mA     test ceiling  {spec['peak_ma']} mA")
    print(f"  Two coded drives  ·  {', '.join(d['buy'])}  ·  minimum {lower} charged slots")
    print(
        "  Each report contributes 1/8 of its work. Conditional error radius",
        str(float(q(d["estimator"]["radius_pj"]))),
        "pJ.",
    )
    for key in ("pass", "fail"):
        args = (spec, invoice, load(key + "/reports"), load(key + "/readout"))
        out = check_readout(*args)
        a, b = map(q, out["interval_pj"])
        print(f"  Cable {key:4}   {float(a):7.3f} to {float(b):7.3f} pJ    {out['status']}")
        if key == "pass":
            challenged = verify_stress(*args, load("pass/finite"), slope=10)
    print("  Both cable models fit the pilot. The decision limit is 245 pJ.")
    print("\nTest the assumption that terminal behavior remains linear above 10 mA.")
    print("  A pair matches every allowed drive, even with perfect voltage readout.")
    print(
        f"  At design peak   {float(q(challenged['base_witness_pj'])):.3f} versus "
        f"{float(q(challenged['expanded_witness_pj'])):.3f} pJ"
    )
    print(
        f"  At 10 ohms maximum added slope, the certified grid setting is {challenged['basis_points'] / 100}%."
    )
    views = {}
    for key in ("same-budget", "critical", "fixed-noise", "fixed-replay"):
        views[key] = check(load(key + "/spec"), load(key + "/certificate"))
    gain = q(views["same-budget"]["estimator"]["radius_pj"]) / q(d["estimator"]["radius_pj"])
    require(
        gain == 16
        and views["critical"]["minimum_slots"] == "infinite"
        and views["fixed-noise"]["estimator"]["radius_pj"]
        == views["fixed-replay"]["estimator"]["radius_pj"],
        "Unexpected work control",
    )
    print("  A 1/9000 ohm repeatable slot variation defeats the 0.30 pJ margin.")
    print("  Equal time and peak give a 16-fold radius gain on this constructed case.")
    print("  With equal squared-current caps and fixed error, the methods tie.")
    print("  Net work includes stored energy. This calculation does not authorize operation.")


if __name__ == "__main__":
    from tools.cases import ROOT

    report(lambda name: read(ROOT / "examples" / (name + ".json")))

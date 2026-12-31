"""Pin the new prices and follow-up outcomes to their machine records."""

from __future__ import annotations

from fork.io import read, require, sha

from .carryover_preview import explain
from .cases import ROOT
from .claims import references

CASES = ROOT / "results/carryover"
EXAMPLE = ROOT / "examples/carryover"
PINS = {
    "orders": "1f07fceaadf0ccfc076e064053bcaeb577adc412bb0e372de3a43dc3f3dfe741",
    "controls": "7e3ecfb54f1fa8611c8c2f3b645f83dd7489da02311a958d65e3ac7472327401",
    "score": "ed9795274098ee7267fc640b0ecac8e2c0f7d32a58e7b49412c0b713598b42e3",
    "charge": "d07676c9f19541c162a854f35a0627d29bdae26d09fc2faad978d17510487093",
    "revisit": "f6389068ef3516ead10beb325d5a2104c7d6636f96ec831b8fb913600faaa2d7",
    "opportunity": "78e23aaced20d705031fe2c6502f37d5cb79468b5ffd619cde5f6bb082850398",
}


def facts():
    table = []

    def values(name, keys, **kw):
        path = f"results/carryover/{name}.json"
        table.extend((path, [*keys, k], v) for k, v in kw.items())

    values(
        "orders",
        ["summary"],
        original=50,
        recovered=11,
        request=58,
        pairs=0,
        insufficient_menu=3,
        no_cold_release=35,
        cost=532,
    )
    values("controls", ["crosscheck"], sets=976, undetermined=0, agreed=61)
    for k, price, fails in (
        ("single", 532, 0),
        ("midpoint", 495, 11),
        ("one_mode", 532, 0),
        ("mixtures", 532, 0),
    ):
        values("controls", ["totals", k], cost=price, insufficient=fails, sufficient=58 - fails)
    for name, safe, unsafe, held in (("cold", 58, 0, 3), ("delayed", 6, 27, 28)):
        values(
            "score",
            ["totals", name],
            schedules=61,
            contrasts=58,
            arms=174,
            unsafe=unsafe,
            verified=safe,
            withheld_good=held,
            false_release=0,
        )
    values(
        "charge",
        ["summary"],
        request=58,
        strict=47,
        control_checked=58,
        uniform_pc=7266800000,
        packed_pc=7109600000,
        insufficient_range=3,
    )
    for mode, c, v, final, extra, n in [
        ("ordered", 80, 20, 112, 32, 3),
        ("independent", 315, 22, 342, 27, 1),
    ]:
        values(
            "revisit",
            ["summary", mode, "earlier_refusals"],
            n=55,
            unsafe=27,
            additional=c,
            verified=v,
            additional_arms=3 * c,
            guaranteed=49,
            false_release=0,
        )
        values(
            "opportunity",
            ["summary", mode, "earlier_refusals"],
            n=55,
            unsafe=27,
            contrasts=final,
            arms=3 * final,
            extra=extra,
            new_passes=n,
            verified=23,
            withheld_good=5,
            false_release=0,
        )
        early = 17 if mode == "ordered" else 27
        free = 6 if mode == "ordered" else 0
        values(
            "revisit",
            ["summary", mode, "all"],
            n=61,
            guaranteed=55,
            immediately_verified=free,
            positive_price=55 - free,
            no_guarantee=6,
            early_stops=early,
        )
        values("revisit", ["summary", mode, "earlier_refusals"], early_stops=early)
        values(
            "opportunity",
            ["summary", mode, "all"],
            verified=29,
            false_release=0,
            contrasts=112 if mode == "ordered" else 426,
        )
    for keys, value in [
        (["disagree_on_claim"], True),
        (["breach_slot"], 3),
        (["limit_mv"], "7/2"),
    ]:
        table.append(("examples/carryover/pair.json", keys, value))
    return references(table)


def verify(*, full=False):
    explain(lambda k: read(EXAMPLE / (k + ".json")), verbose=False)
    for name, digest in PINS.items():
        require(sha(read(CASES / (name + ".json"))) == digest, "Check history evidence " + name)
    rows = facts()
    require(rows == read(ROOT / "research/carryover-evidence.json"), "Wrong history claim ledger")
    print("Checked", len(rows), "carryover facts and eight replayable cases", flush=True)
    from bench import history_reference

    history_reference.run()
    if full:
        from bench import (
            carryover_compare,
            carryover_orders,
            carryover_score,
            conditioning,
            opportunity,
            revisit,
        )

        orders = CASES / "orders.json"
        carryover_compare.compare(carryover_orders.verify(orders))
        carryover_score.score(orders, CASES / "score.json")
        conditioning.study(CASES / "charge.json")
        revisit.run(CASES, CASES / "revisit.json")
        opportunity.run(CASES / "opportunity.json")


if __name__ == "__main__":
    verify()

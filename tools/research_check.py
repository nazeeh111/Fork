"""A narrow verifier for the optional Z Factor result record."""

from __future__ import annotations

import json
import sys
from itertools import combinations

from fork.check import check
from fork.frontier import check_frontier
from fork.io import q, read, require

from .cases import ROOT


def evaluate(response):
    d = read(ROOT / "results/contact/receipt.json")
    x = {
        k: read(ROOT / "examples/contact" / (k + ".json"))
        for k in ("design", "claim", "evidence", "budget")
    }
    check(d, **x)
    doc = read(ROOT / "results/contact/frontier.json")
    r = check_frontier(d, doc, radius=1)
    evidence = response["certificate"]
    require(evidence == read(ROOT / "research/answer.json")["certificate"], "Unrecognized result")
    require(
        [s["through"] for s in r["stages"]] == evidence["last_included"]
        and [s["minimum"] for s in r["stages"]] == evidence["prices"],
        "Price curve differs",
    )
    query = r["query"]
    pair = query["cheaper_counterexample"]
    require(
        evidence["lower_pair_mW"] == [pair[k]["task_mW"] for k in ("low", "high")]
        and evidence["upper_width_mW"] == query["width_upper_mW"]
        and pair["cost"] == 9,
        "Counterexample differs",
    )
    menu = x["budget"]["actions"]
    best = None
    for n in range(len(menu) + 1):
        for choice in combinations(menu, n):
            # Independently evaluate the upper guarantee at the specified radius.
            spent = sum(a["cost"] for a in choice)
            sizes = {
                k: 2 * q(v) for a in choice for k, v in a["error"].items() if k.endswith(".re")
            }
            common = min([q(".8"), *sizes.values()])
            width = sum(v * min(sizes.get(k, 4), common + 2) for k, v in (("a.re", 9), ("b.re", 4)))
            if width <= 4 and (best is None or spent < best):
                best = spent
    require(best == 12, "Unexpected lower-cost solution")
    return dict(
        status="conditional",
        assumptions=[
            "A common contact and an allowed common lead at the recorded operating condition.",
            "An otherwise arbitrary passive series one-port, allowing ideal LC. Its real and imaginary components are bounded at all eight tones by the selected radius in mOhm.",
            "The independent bounded report boxes, menu and prices in examples/contact. Deterministic adaptive policies and the worst crossing width criterion.",
            "The finite-sample realization argument in research/foster.md and the physical correspondence of the coordinate bounds in research/frontier.md.",
        ],
        verified_claim="The supplied certificate verifies prices 1, 2, 7, 9 and 12 on the submitted drive-contact data under the stated linear, passive and interval assumptions.",
        detail="Rechecked every rational switch point, the cheaper lower pair and all 32 permitted batches at radius 1 mOhm. The network theorem and implementation correspondence are separate mathematical premises.",
    )


if __name__ == "__main__":
    try:
        packet = json.load(sys.stdin)
        reply = packet.get("response", packet.get("answer", packet))
        print(json.dumps(evaluate(reply)))
    except (TypeError, ValueError, KeyError, OSError, ArithmeticError) as error:
        print(json.dumps(dict(status="unresolved", detail=str(error))))

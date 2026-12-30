"""A complete decision in the standard library, suitable for a portable handoff."""

from __future__ import annotations

from fork import check_qualification
from fork.io import q, require


def report(get):
    spec, ask, baseline = [get(k) for k in ("spec", "requirements", "decision")]
    price = check_qualification(spec, ask, baseline)
    require(
        price["status"] == "request" and q(price["minimum_command_ma"]) == q("15.1"),
        "New exposure price",
    )
    print("Charge-preserving qualification    /    simulated 100 ns slots")
    print("  Original peak current 54 mA. The proposed profile fails the 12 mV slot-mean limit.")
    print("  Preserve 9,900 pC. Request one reset measurement at 15.1 mA.")
    print("  A cheaper test leaves at most 9,200 pC deliverable by slot 9. The job needs 9,700 pC.")
    for k in ("linear", "knee"):
        observation = get(k + "-report")
        z = check_qualification(spec, ask, get(k), report=observation)
        measured = float(q(observation["drop_mv"]))
        if k == "linear":
            require(z["status"] == "verified", "Unexpected qualification")
            print(f"  Read {measured:.3f} mV   ·   three-slot revision verified under the contract")
        else:
            require(
                z["status"] == "counterexample"
                and z["observation"]["recovery"]["minimum_delay_slots"] == 4,
                "Unexpected excess-law verdict",
            )
            print(
                f"  Read {measured:.3f} mV  ·   hidden loss defeats it. Recovery requires four slots."
            )
    print("  These are two simulated branches. No authority to run a physical test.")


def meters(example, record, job):

    from fork.tradeoffs import check as trade

    z = trade(job("spec"), job("requirements"), example("accelerator/meters"), record("delays"))
    require(
        [(r["first"], r["minimum_credits"]) for r in z["ranges"]] == [(0, None), (3, 2), (4, 1)],
        "Changed price breakpoints",
    )
    print(
        "  Separate instrument menu. Allowing four slots of delay reduces the cost from 2 to 1 credit."
    )

    def dual(k):
        return example("dual-range/" + k)

    s, a, m = dual("spec"), dual("requirements"), dual("meters")
    brief = check_qualification(s, a, record("dual/decision"), menu=m)
    require(brief["minimum_credits"] == 3, "Changed portfolio")
    for k, state in (("linear-2", "verified"), ("loss-2", "counterexample")):
        z = check_qualification(s, a, record("dual/" + k), menu=m, report=dual(k))
        require(z["status"] == state, "Changed meter decision")
    print()
    print("Imperfect meters    /    two ranges can be better than one")
    print("  One offered test suffices at nine credits. The cheapest pair costs three.")
    print("  Every cheaper option admits a loss that blocks at least 100 pC of a 500 pC job.")
    print("  One returned pair verifies 3 mA then 2 mA. The other contradicts that release.")

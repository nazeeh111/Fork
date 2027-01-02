"""Compile successive site readings and a drifting correction from ordinary CSV."""

import csv
from io import StringIO

from fork.io import fields, label, natural, plain, require

from .engine import number, parse

HEADER = "site,reported,error,limit,guard,retest_cost,standard_cost"


def table(text, contract):
    """Each row is one site and one epoch. A blank cost forbids purchase."""
    fields(
        contract,
        (
            "format",
            "units",
            "basis",
            "source",
            "budget",
            "offset",
            "step",
            "range",
            "retest_error",
            "standard_error",
        ),
        ("approval",),
    )
    require(contract["format"] == "fork.drift/1", "Expected a drift contract")
    radius, step = number(contract["offset"]), number(contract["step"])
    meter, standard = number(contract["retest_error"]), number(contract["standard_error"])
    require(min(radius, step, meter, standard) >= 0, "Negative error or drift")
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    require(next(rows, None) == HEADER.split(","), "Expected " + HEADER)
    nodes, links, limits, guard, actions = {}, [], {}, {}, []
    previous = None
    for row in rows:
        require(len(row) == 7, "Expected seven fields per site")
        name, reading, err, limit, margin, retest, control = row
        label(name)
        y, e, b, g = map(number, (reading, err, limit, margin))
        require(min(e, g) >= 0 and len(name) <= 70, "Negative error, guard or oversized site name")
        x, z = "site." + name, "zero." + name
        require(x not in nodes, "Repeated site")
        nodes[x] = contract["range"]
        nodes[z] = [-radius, radius]
        # Measured uncorrected value is true response minus signed correction.
        links.append(dict(left=x, right=z, lower=y - e, upper=y + e))
        if previous is not None:
            links.append(dict(left=z, right=previous, lower=-step, upper=step))
        previous = z
        limits[x] = b
        guard[x] = b - g
        for price, node, error in ((control, z, standard), (retest, x, meter)):
            if price:
                require(
                    price.isascii() and price.isdecimal(), "Use a positive integer or blank price"
                )
                actions.append(
                    dict(id=node, node=node, error=error, cost=natural(int(price)), permitted=True)
                )
        require(len(nodes) <= 2048 and len(actions) <= 1024, "Reduce the panel size")
    doc = plain(
        dict(
            format="fork.bridge/1",
            nodes=nodes,
            links=links,
            targets=limits,
            reference=guard,
            actions=actions,
            **{
                k: contract[k]
                for k in ("units", "basis", "budget", "source", "approval")
                if k in contract
            },
        )
    )
    parse(doc)
    return doc


def demo():
    """A symmetric panel of original synthetic observations, all in mΩ."""
    rows = [HEADER]
    for i in range(1, 26):
        rows.append(f"J{i:02d},4.93,0.01,5,0.20,1,{1 if i == 13 else ''}")
    contract = dict(
        format="fork.drift/1",
        units="mohm",
        source="synthetic",
        basis="Constructed offset drift after each site. A stored standard is available at the midpoint.",
        range=[0, 10],
        offset="0.5",
        step="0.012",
        standard_error="0.015",
        retest_error="0.02",
        budget=1,
    )
    return "\n".join(rows) + "\n", contract

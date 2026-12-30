"""Reuse the independent physical-slot optimization on all registered applications."""

from fork.io import q, read, require, sha, write

from .current_study import questions


def grid_check(outcomes, path, out, solve):
    from .receipt_pins import pinned

    runs = pinned("solver", read(path / "oracle.json"))["cases"]
    require(
        len(runs) == 48 and sum(d["solves"] for d in runs.values()) == 344, "Wrong reference effort"
    )
    if not solve:
        new = pinned("signed_solver", read(out / "oracle.json"))["cases"]
        require(
            len(new) == 16 and sum(d["solves"] for d in new.values()) == 144,
            "Wrong ringing solve count",
        )
        runs = {**runs, **new}
        require(set(runs) == set(outcomes["outcomes"]), "Mismatched comparison cohorts")
    ring = {}
    for key, _, s in questions(path):
        if key[0] == "D" and solve:
            from .current_compare import search

            price, n = search(s)
            ring[key] = dict(grid_tenths=price, solves=n)
        else:
            price = runs[key]["grid_tenths"]
        actual = outcomes["outcomes"][key]["command_ma"]
        require(
            (None if actual is None else 10 * q(actual)) == price,
            "Independent price agreement failed for " + key,
        )
    if solve:
        report = dict(
            format="fork.ringing-grid/1",
            summary=sha(outcomes),
            cases=ring,
            scope="Independent integer-program comparison in increments. Solver feasibility statuses do not constitute formal proofs.",
        )
        write(out / "oracle.json", report)
    require(
        pinned("signed_solver", read(out / "oracle.json"))["summary"] == sha(outcomes),
        "Changed signed-case ledger",
    )
    print("Instrument-grid comparisons reconciled", flush=True)

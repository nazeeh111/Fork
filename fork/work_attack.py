"""Instantiate a price obstruction as two testable passive physical models."""

from __future__ import annotations

from .io import Q, encode, fields, items, plain, q, require, sha
from .work import dot, from_rows, line, parse, replay_amplitudes, work
from .work_check import check, covered, extent, midpoint, survive

FORMAT = "fork.work-attack/1"


def channel(p, trial):
    """Actual single-echo parameters for the long word.

    All shorter supports see no echo. The extreme-lag product can never
    vanish on a nonzero record once the exterior zeros are removed.
    """
    x = replay_amplitudes(p, trial.drive)
    return (*extent(x), dot(x, x))


def tune(p, base, batch):
    from copy import deepcopy

    k = base["minimum_essential_span"] - 1
    longest = base["maximum_cheap_length"]
    terms = [channel(p, a) for a in batch]
    active = [v for v in terms if v[0] > k]
    require(len(active) <= 1, "Two long records cannot fit at this cost")
    if not active:
        return base["pairs"][0]
    size, product, energy = active[0]
    require(
        size <= longest and abs(product) >= p.gain * p.gain, "Record violates drive constraints"
    )
    reflection = -(max(Q(0), energy - k) * p.gain * p.gain) / (2 * (longest - k) * product)
    require(abs(reflection) <= Q(1, 2), "Echo budget exceeded")
    realizations = deepcopy(base["pairs"][0])
    for role, orientation in (("passing", -1), ("failing", 1)):
        port = realizations[role]
        initial = port["lines"][0]
        port["lines"] = [
            line(q(initial["ohm"]), orientation * reflection, (size - 1) * len(p.target))
        ]
    return realizations


def parse_attempt(p, proof, attempt):
    fields(attempt, ("format", "certificate", "trials"))
    require(
        attempt["format"] == "fork.work-attempt/1" and attempt["certificate"] == sha(proof),
        "Attempt is unrelated to this price claim",
    )
    return tuple(from_rows(p, [t])[0] for t in items(attempt["trials"], 256, allow_empty=True))


def evaluate(spec, certificate, attempt, pair):
    check(spec, certificate)
    p = parse(spec)
    selected = parse_attempt(p, certificate, attempt)
    worlds = survive(p, pair, p.guard)
    require(all(covered(p, worlds, a) for a in selected), "A report distinguishes the pair")
    return plain(
        dict(
            cost_slots=sum(a.cost for a in selected),
            common_pj=[midpoint(p, a) for a in selected],
            target_pj=[work(p, z, p.desired) for z in worlds],
            matched_history=len(p.history),
            scope="Two passive ports give the same admissible reports and opposite clear outcomes. Specific attempted observations only.",
        )
    )


def attack(spec, certificate, attempt):
    d = check(spec, certificate)
    p = parse(spec)
    rows = parse_attempt(p, certificate, attempt)
    base = d["fundamental"]
    probes = base["pairs"]
    if base["kind"] == "six_block" and sum(a.cost for a in rows) < base["cost_lower_slots"]:
        from .work import abstract_replay
        from .work_six import perturb

        size = len(p.target)
        words = [replay_amplitudes(p, a.drive) for a in rows]
        ports = perturb(abstract_replay(p), words)
        probes = [
            {
                k: dict(
                    port, lines=[dict(t, round_trip=t["round_trip"] * size) for t in port["lines"]]
                )
                for k, port in ports.items()
            }
        ]
    if base["kind"] == "polarity_echo" and sum(a.cost for a in rows) < base["cost_lower_slots"]:
        probes = [tune(p, base, rows)]
    for pair in [*probes, *certificate["proof"]["attacks"]]:
        worlds = survive(p, pair, p.guard)
        if all(covered(p, worlds, r) for r in rows):
            output = plain(pair)
            return dict(
                format=FORMAT,
                attempt=sha(attempt),
                ports=output,
                result=evaluate(spec, certificate, attempt, output),
            )
    raise ValueError("No attack in this certificate covers the specified batch")


def verify(spec, certificate, attempt, document):
    fields(document, ("format", "attempt", "ports", "result"))
    require(
        document["format"] == FORMAT and document["attempt"] == sha(attempt), "Changed probe batch"
    )
    expected = evaluate(spec, certificate, attempt, document["ports"])
    require(encode(expected) == encode(document["result"]), "Inconsistent attack")
    return expected

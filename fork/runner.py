"""Receipt-scoped execution on deterministic offline sources only.

The root of trust is local control of the fixture and approval record. A digest
binds them to the request. It is not an identity signature or hardware permit.
"""

from __future__ import annotations

from pathlib import Path

from .io import encode, fields, items, q, read, require, sha, write
from .operations import request, validate_observation


def grant_for(receipt, fixture, *, passive=False):
    prop = request(receipt, passive=passive)
    require(prop["source"] in ("synthetic", "archive"), "No real-instrument execution")
    return dict(
        format="fork.offline-approval/1",
        request=sha(prop),
        fixture=sha(fixture),
        action=prop["action"],
        max_cost=prop["cost"],
        mode="offline_only",
    )


def validate(receipt, fixture, approval, *, passive=False):
    prop = request(receipt, passive=passive)
    require(
        encode(approval) == encode(grant_for(receipt, fixture, passive=passive)),
        "Need an approval for this exact offline request, fixture and cost",
    )
    fields(fixture, ("format", "condition", "backend", "payload"))
    require(
        fixture["format"] == "fork.offline/1" and fixture["condition"] == prop["condition"],
        "Wrong offline fixture",
    )
    mode = fixture["backend"]
    require(
        (mode == "ngspice" and prop["source"] == "synthetic" and "frequencies_hz" in prop)
        or (mode == "table" and prop["source"] == "archive"),
        "Backend and evidence provenance differ",
    )
    return prop


def confirm(prop, fixture, answer):
    """Check all purchased values again on resume, without invoking an instrument."""
    from .nodal import port

    payload = fixture["payload"]
    if fixture["backend"] == "table":
        require(
            type(payload) is dict
            and all(k in payload and q(payload[k]) == q(v) for k, v in answer["values"].items()),
            "Recorded archive values changed",
        )
    else:
        from .spice import validate_elements

        validate_elements(payload)
        hz = prop["frequencies_hz"]
        expected = {}
        for f in set(hz.values()):
            expected[f] = 0j if payload == ["Vshort port 0 0"] else port(payload, q(f))
        for k, v in answer["values"].items():
            value = expected[hz[k]]
            field = value.imag if k.endswith(".im") else value.real
            require(
                abs(float(q(v)) - field) <= 1e-6 * max(1.0, abs(field)),
                "Recorded simulator values failed an independent circuit check",
            )


def execute(receipt, fixture, approval, *, output=None, passive=False):
    """Run a single scoped offline observation, preserving an existing valid record."""
    prop = validate(receipt, fixture, approval, passive=passive)
    keys = sorted(prop["error"])
    mode = fixture["backend"]
    ref = f"{mode} offline approval {sha(approval)}"
    if output is not None and Path(output).exists():
        require(not Path(output).is_symlink(), "Refusing a redirected observation")
        previous = read(output)
        validate_observation(prop, previous)
        require(previous["reference"] == ref, "Existing observation belongs to a different source")
        confirm(prop, fixture, previous)
        return previous
    payload = fixture["payload"]
    if mode == "ngspice":
        from .spice import measure

        rows = items(payload, 256)
        require(all(type(x) is str and len(x) <= 180 for x in rows), "Invalid branch data")
        f = prop["frequencies_hz"]
        requested = sorted({q(f[k]) for k in keys})
        y = measure(rows, requested)
        values = {k: str(y[2 * requested.index(q(f[k])) + int(k.endswith(".im"))]) for k in keys}
    else:
        require(type(payload) is dict and set(keys) <= payload.keys(), "Missing archive channels")
        values = {k: str(q(payload[k])) for k in keys}
    obs = dict(
        format="fork.observation/1",
        parent=prop["parent"],
        source=prop["source"],
        condition=prop["condition"],
        action=prop["action"],
        values=values,
        reference=ref,
        acceptance=None,
    )
    validate_observation(prop, obs)
    confirm(prop, fixture, obs)
    if output is not None:
        write(output, obs)
    return obs

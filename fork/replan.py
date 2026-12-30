"""Digitize a clock receipt. Validate code and proof together before use."""

from __future__ import annotations

from pathlib import Path

from .adc import check_digital, search
from .code_tree import check_tree, code_header, solve
from .io import fields, read, require, write


def validate(spec, clock, bundle, *, quantum_uv=1000, full_scale_uv=5000000):
    fields(bundle, ("digital", "fallback", "tree", "header"))
    require(
        isinstance(bundle["fallback"], str) and isinstance(bundle["header"], str),
        "Expected C source",
    )
    params = dict(quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
    raw = bundle["fallback"].encode("ascii")
    args = (spec, clock, bundle["digital"], raw)
    initial = check_digital(*args, **params)
    meta = bundle["digital"]["integer"]
    use_tree = False
    lower = initial["earliest_tick_lower"]
    tick = initial["by_tick"]
    if bundle["tree"] is not None:
        result = check_tree(*args, bundle["tree"], **params)
        if result["status"] == "obstructed":
            lower = tick
        if result["status"] == "separated":
            tick = lower
            use_tree = True
            meta, raw = code_header(*args, bundle["tree"], **params)
    require(bundle["header"].encode("ascii") == raw, "Wrong selected program")
    return dict(
        earliest_tick_lower=lower,
        by_tick=tick,
        exact=tick == lower,
        quantum_uv=quantum_uv,
        uses_tree=use_tree,
        function=meta["function"],
        sample_ticks=meta["contract"]["signals"]["ticks"],
        scope=initial["scope"],
    )


def generate(spec, clock, *, quantum_uv=1000, full_scale_uv=5000000):
    pins = dict(quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
    digital, raw = search(spec, clock, **pins)
    source = raw
    tree = None
    r = digital["result"]
    if r["by_tick"] == r["earliest_tick_lower"] + 1:
        tree = solve(spec, clock, digital, raw, **pins)
        if tree["result"]["status"] == "separated":
            _, source = code_header(spec, clock, digital, raw, tree, **pins)
    bundle = dict(digital=digital, fallback=raw.decode(), tree=tree, header=source.decode())
    validate(spec, clock, bundle, **pins)
    return bundle


def save_checked(spec, clock, bundle, path, **pins):
    result = validate(spec, clock, bundle, **pins)
    folder = Path(path)
    # Each write is exclusive. Even on interrupted exports neither bare file
    # is accepted without the other and the parent input pins.
    write(folder / "proof.json", {k: v for k, v in bundle.items() if k != "header"})
    write(folder / "filter.h", bundle["header"].encode())
    require(
        inspect(spec, clock, folder, **pins) == result, "Different digitized result after saving"
    )
    return result


def inspect(spec, clock, folder, **pins):
    p = Path(folder)
    bundle = read(p / "proof.json")
    fields(bundle, ("digital", "fallback", "tree"))
    return validate(
        spec, clock, dict(bundle, header=(p / "filter.h").read_bytes().decode("ascii")), **pins
    )

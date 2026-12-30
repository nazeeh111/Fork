"""Unambiguous decimal input, deterministic receipts and no-clobber local records."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from fractions import Fraction
from pathlib import Path

Q = Fraction


def require(test, message):
    if not test:
        raise ValueError(message)


def q(value):
    if type(value) is Q:
        return value
    require(type(value) in (str, int, float), "Expected a rational number")
    t = str(value)
    require(
        len(t) < 250
        and re.fullmatch(
            r"[+-]?(?:[0-9]+(?:/[0-9]+|\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?", t
        ),
        "Use a finite decimal or integer fraction",
    )
    a = Q(t)
    require(
        a.numerator.bit_length() <= 1024 and a.denominator.bit_length() <= 1024,
        "Number outside supported range",
    )
    return a


def label(s):
    require(
        isinstance(s, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,79}", s), "Invalid name"
    )
    return s


def words(s):
    require(
        isinstance(s, str) and 0 < len(s.strip()) <= 800 and s.isprintable(),
        "Expected nonempty text",
    )
    return s


def fields(x, required, other=()):
    require(
        type(x) is dict and set(required) <= set(x) <= set(required) | set(other),
        f"Expected {tuple(required)}, optional {tuple(other)}",
    )


def items(a, n=512, allow_empty=False):
    require(type(a) is list and (bool(a) or allow_empty) and len(a) <= n, "Invalid list length")
    return a


def natural(x, *, zero=False):
    require(
        type(x) is int and int(not zero) <= x <= 10**12, "Cost or count must be an integer in range"
    )
    return x


def pairs(entries):
    d = {}
    for key, value in entries:
        require(key not in d, "Duplicate JSON key")
        d[key] = value
    return d


def invalid(_):
    raise ValueError("Nonfinite JSON number")


def loads(s):
    # JSON fractional tokens retain exactly their base-10 representation.
    return json.loads(s, object_pairs_hook=pairs, parse_constant=invalid, parse_float=str)


def read(p):
    return loads(Path(p).read_bytes())


def plain(o):
    if type(o) is Q:
        return str(o)
    if isinstance(o, float):
        if not math.isfinite(o):
            raise ValueError("Nonfinite number")
        return str(o)
    if isinstance(o, tuple | list):
        return [plain(x) for x in o]
    if isinstance(o, dict):
        require(all(isinstance(k, str) for k in o), "Object names must be strings")
        return {k: plain(v) for k, v in o.items()}
    if type(o) in (str, int, bool, type(None)):
        return o
    raise TypeError("Expected a JSON value")


def encode(o):
    return (
        json.dumps(
            plain(o), sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        )
        + "\n"
    ).encode()


def sha(o):
    return hashlib.sha256(encode(o)).hexdigest()


def write(path, data):
    """Atomic exclusive creation. An identical retry preserves the original."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    raw = data if isinstance(data, bytes) else encode(data)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".part") as f:
        tmp = Path(f.name)
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    try:
        try:
            os.link(tmp, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != raw:
                raise FileExistsError(f"Refusing to change {path}") from None
        require(path.read_bytes() == raw, "Readback differs")
    finally:
        tmp.unlink(missing_ok=True)
    return path

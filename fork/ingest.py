"""Import a permissioned pilot sweep without assuming a sensor or executing a file.

CSV columns are frequency_hz,re_mohm,im_mohm. Touchstone input must be one-port
S RI, with a single explicit option line and real positive reference resistance.
The complex S11 error bound is a disc radius. All conversion bounds use fractions.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re

from .check import display
from .io import Q, fields, items, label, plain, q, require, words


def reflection(re_s, im_s, z0, disc):
    x, y, r, e = map(q, (re_s, im_s, z0, disc))
    norm = (1 - x) ** 2 + y * y
    d = max(abs(1 - x), abs(y))
    require(
        r > 0 and 0 <= e < d,
        "Reference or reflection bound invalid or too close to the open circuit",
    )
    real = 1000 * r * (1 - x * x - y * y) / norm
    imaginary = 2000 * r * y / norm
    error = 2000 * r * e / (d * (d - e))
    return real, imaginary, error


def s1p(raw, eps):
    scale = {"HZ": 1, "KHZ": 1000, "MHZ": 10**6, "GHZ": 10**9}
    freq = ref = None
    prev = Q(0)
    for line in raw.decode("ascii").splitlines():
        parts = line.split("!", 1)[0].strip().upper().split()
        if not parts:
            continue
        if parts[0] == "#":
            require(
                freq is None
                and len(parts) == 6
                and parts[1] in scale
                and parts[2:5] == ["S", "RI", "R"],
                "Require a single explicit # UNIT S RI R OHMS line",
            )
            freq, ref = scale[parts[1]], q(parts[5])
            continue
        require(freq and len(parts) == 3, "Use one S11 real-imaginary row per frequency")
        f = q(parts[0]) * freq
        require(f > prev, "Sweep must be strictly increasing and positive")
        prev = f
        yield f, reflection(parts[1], parts[2], ref, eps)


def impedance_csv(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    require(
        next(reader, None) == ["frequency_hz", "re_mohm", "im_mohm"],
        "Expected frequency_hz,re_mohm,im_mohm",
    )
    for row in reader:
        require(len(row) == 3, "Invalid impedance row")
        f, r, x = map(q, row)
        yield f, (r, x, Q(0))


def attestation(scope):
    fields(scope, ("local_permission", "quality_checked", "raw_sha256", "calibration"))
    require(
        isinstance(scope["raw_sha256"], str) and len(set(scope["raw_sha256"])) > 1,
        "Expected non-placeholder source digest",
    )
    require(
        scope["quality_checked"] is True and re.fullmatch("[0-9a-f]{64}", scope["raw_sha256"]),
        "Require operator QC and raw file digest",
    )
    for name in ("local_permission", "calibration"):
        require(
            words(scope[name]).strip().lower()
            not in ("unknown", "pending", "none", "example", "n/a"),
            "A local permission and calibration reference are required",
        )


def ingest(design, spec, raw):
    fields(
        spec,
        (
            "format",
            "encoding",
            "condition",
            "source",
            "reference",
            "sha256",
            "tones",
            "systematic_mohm",
        ),
        ("reflection_disc", "approval"),
    )
    require(type(raw) is bytes and len(raw) <= 8_000_000, "Expected a sweep of at most 8 MB")
    require(
        spec["format"] == "fork.capture/1"
        and design["format"] == "fork.design/1"
        and design["plant"]["kind"] == "impedance",
        "Use a one-port design",
    )
    require(
        spec["source"] in ("synthetic", "archive", "permissioned")
        and design["condition"] == spec["condition"],
        "Wrong provenance or condition",
    )
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == spec["sha256"], "Sweep digest changed")
    names = items(spec["tones"], 50)
    require(len(set(names)) == len(names), "Repeated pilot name")
    if spec["encoding"] == "s1p":
        require("reflection_disc" in spec, "Specify complex S11 error")
        rows = s1p(raw, spec["reflection_disc"])
    else:
        require(
            spec["encoding"] == "csv" and "reflection_disc" not in spec,
            "Use S1P or CSV with consistent units",
        )
        rows = impedance_csv(raw)
    by_hz = {}
    for f, values in rows:
        require(
            f > 0 and f not in by_hz and len(by_hz) < 100000, "Invalid or repeated sweep frequency"
        )
        by_hz[f] = values
    total = q(spec["systematic_mohm"])
    require(total >= 0, "Need a nonnegative absolute error envelope")
    observations = []
    for name in names:
        label(name)
        hz = q(design["plant"]["tones_hz"][name])
        require(hz in by_hz, "Exact design frequency absent. No interpolation performed")
        r, x, err = by_hz[hz]
        for axis, v in (("re", r), ("im", x)):
            # Normalize long fractions to a conservative enclosure for downstream tools.
            value = display(v, digits=15)
            radius = display(total + err + abs(q(value) - v), up=True, digits=15)
            observations.append(dict(channel=name + "." + axis, value=value, error=radius))
    ref = words(spec["reference"])
    if spec["source"] == "permissioned":
        attestation(spec["approval"])
        require(spec["approval"]["raw_sha256"] == digest, "QC belongs to another sweep")
    else:
        require("approval" not in spec, "No operator approval for simulation or archive data")
    record = dict(
        format="fork.evidence/1",
        source=spec["source"],
        reference=words(f"{ref} | {digest}"),
        condition=spec["condition"],
        observations=observations,
        trials=[],
    )
    if spec["source"] == "permissioned":
        record["approval"] = spec["approval"]
    return plain(record)

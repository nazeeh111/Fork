"""Reduce irregular time records to checked, bounded slot measurements.

The voltage bound is conditional on the submitted within-slot slew
limit and acquisition error. No continuity is assumed across a switching
edge. Currents must be held, with zero forced after an impulse.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from itertools import pairwise
from pathlib import Path

from .ingest import attestation
from .io import Q, fields, items, label, natural, plain, q, read, require, sha, words
from .trace import MAX, scalar

KEYS = ("time_ns", "current_ma", "drop_mv")
SCALE = 10**12
LIMIT = 20_000_000


def upper(times, samples, period, rate, error):
    """Integral of the pointwise minimum of the sample upper cones."""
    heights = [y + error for y in samples]
    for j in range(1, len(times)):
        heights[j] = min(heights[j], heights[j - 1] + rate * (times[j] - times[j - 1]))
    for j in reversed(range(len(times) - 1)):
        heights[j] = min(heights[j], heights[j + 1] + rate * (times[j + 1] - times[j]))
    require(
        all(h >= v - error for h, v in zip(heights, samples, strict=True)),
        "No within-slot voltage fits the slew and error bounds",
    )
    first, last = times[0], period - times[-1]
    area = first * heights[0] + last * heights[-1] + rate * (first * first + last * last) / 2
    for (a, b), (x, y) in zip(pairwise(times), pairwise(heights), strict=True):
        d = b - a
        # The two lines meet inside this interval. The cap above the
        # interpolating chord has a triangular area, zero for equal slopes.
        area += d * (x + y) / 2
        if rate:
            area += ((rate * d) ** 2 - (y - x) ** 2) / (4 * rate)
    return area / period


def enclosure(lo, hi):
    """Center and outward radius on the input grid of the trace verifier."""
    require(lo <= hi, "Empty measurement interval")
    mid = Q(round(SCALE * (lo + hi) / 2), SCALE)
    radius = Q(-((-max(mid - lo, hi - mid) * SCALE) // 1), SCALE)
    return scalar(mid), scalar(radius)


def number(s):
    z = q(s.strip())
    require(
        10**24 % z.denominator == 0 and abs(z) <= 10**15,
        "Use decimal channel readings with at most 24 fractional places",
    )
    return z


def transforms(config, header):
    fields(config, KEYS)
    require(
        len(header) == len(set(header)) and 3 <= len(header) <= 256, "Duplicate or missing header"
    )
    result = []
    for key in KEYS:
        col = config[key]
        fields(col, ("name", "scale", "offset"))
        name = words(col["name"])
        scale, offset = q(col["scale"]), q(col["offset"])
        require(
            name in header and scale and (key != "time_ns" or scale > 0),
            "Missing channel or invalid scale for " + key,
        )
        result.append((header.index(name), scale, offset))
    require(len({i for i, _, _ in result}) == 3, "One channel cannot stand for two measurements")
    return result


def reduce_capture(meta, raw):
    fields(
        meta,
        (
            "format",
            "source",
            "reference",
            "kind",
            "slot_ns",
            "slots",
            "start_ns",
            "max_gap_ns",
            "time_error_ns",
            "slew_mv_per_ns",
            "voltage_error_mv",
            "current_error_ma",
        ),
        ("columns", "approval"),
    )
    require(
        meta["format"] == "fork.scope/1" and meta["kind"] in ("impulse", "reset"),
        "Specify a held impulse or a single reset observation",
    )
    n = natural(meta["slots"])
    require(n <= MAX and (meta["kind"] == "impulse" or n == 1), "Reset acquisitions have one slot")
    require(isinstance(raw, bytes) and len(raw) <= LIMIT, "Expected a local CSV of at most 20 MB")
    digest = hashlib.sha256(raw).hexdigest()
    source = meta["source"]
    require(source in ("synthetic", "archive", "permissioned"), "Check the declared source")
    if source == "permissioned":
        require("approval" in meta, "Approval is required before importing a physical record")
        attestation(meta["approval"])
        require(meta["approval"]["raw_sha256"] == digest, "Approval covers a different waveform")
    else:
        require("approval" not in meta, "Mixed sources")
    reference = words(meta["reference"])
    t0 = q(meta["start_ns"])
    period, gap, jitter, rate, err, eta = (
        scalar(meta[k])
        for k in (
            "slot_ns",
            "max_gap_ns",
            "time_error_ns",
            "slew_mv_per_ns",
            "voltage_error_mv",
            "current_error_ma",
        )
    )
    require(
        0 <= 2 * jitter < period and 0 < gap <= period and min(rate, err, eta) >= 0,
        "Invalid period, timing, slew or instrument error",
    )
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    defaults = {key: dict(name=key, scale=1, offset=0) for key in KEYS}
    cfg = transforms(meta.get("columns", defaults), header)
    samples = [[] for _ in range(n)]
    prev = None
    skipped = 0
    count = 0
    for count, row in enumerate(reader, 1):
        require(
            len(row) == len(header) and count <= 200000, "Invalid channel count or oversized trace"
        )
        t, i, v = (number(row[k]) * scale + z for k, scale, z in cfg)
        require(prev is None or t > prev, "Timestamps must be strictly increasing")
        prev = t
        slot = (t - t0) // period
        x = t - t0 - slot * period
        if not (0 <= slot < n and jitter < x < period - jitter):
            # Clocks may straddle edges. Dropping an ambiguous sample
            # relaxes the model and increases the uncertainty near the edge.
            skipped += 1
            continue
        samples[slot].append((x, i, v))
    intervals = []
    counts = []
    widest = Q(0)
    reading = None
    errors = []
    voltages = []
    for j, data in enumerate(samples, 1):
        require(data, f"No unambiguous samples in slot {j}")
        times, amps, drops = zip(*data, strict=True)
        largest = max(b - a for a, b in pairwise((Q(0), *times, period)))
        require(largest <= gap, f"Slot {j} exceeds the allowed timestamp gap")
        widest = max(largest, widest)
        lo, hi = max(amps) - eta, min(amps) + eta
        require(lo <= hi, f"Slot {j} is inconsistent with a held current")
        if j == 1:
            reading = enclosure(lo, hi)
            interval = [lo, hi]
            require(reading[0] > reading[1], "The pulse must be strictly positive")
        else:
            require(lo <= 0 <= hi, f"Slot {j} contradicts the forced zero-current tail")
        e = err + rate * jitter
        top = upper(times, drops, period, rate, e)
        bottom = -upper(times, tuple(-v for v in drops), period, rate, e)
        mid, radius = enclosure(bottom, top)
        intervals.append([bottom, top])
        counts.append(len(times))
        errors.append(radius)
        voltages.append(mid)
    amp, amp_error = reading
    return plain(
        dict(
            format="fork.scope-reduction/1",
            kind=meta["kind"],
            source=source,
            slot_ns=period,
            raw_sha256=digest,
            metadata_sha256=sha(meta),
            rows=count,
            used=counts,
            outside_or_edge=skipped,
            max_gap_ns=widest,
            reference=words(f"{reference} | waveform {digest} | calibration {sha(meta)}"),
            interval_ma=interval,
            current_ma=amp,
            current_error_ma=amp_error,
            interval_mv=intervals,
            drop_mv=voltages,
            error_mv=max(errors),
            scope="Assumed held current and per-slot voltage slew. The boxes include jitter and rounding. No interpolation across a slot edge.",
        )
    )


def local(folder, name, suffix):
    require(
        isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}[.]" + suffix, name),
        "Use a simple sibling file name",
    )
    p = Path(folder) / name
    require(
        not p.is_symlink() and p.is_file() and p.stat().st_size <= LIMIT,
        "Missing, linked or oversized local input",
    )
    return p


def source_row(folder, descriptor, spec, kind):
    fields(descriptor, ("id", "scope", "meter"))
    label(descriptor["id"])
    metadata = read(local(folder, descriptor["meter"], "json"))
    require(
        metadata["kind"] == kind
        and metadata["source"] == spec["source"]
        and q(metadata["slot_ns"]) == q(spec["slot_ns"]),
        "The waveform has a different type, source or slot duration",
    )
    raw = local(folder, descriptor["scope"], "csv").read_bytes()
    z = reduce_capture(metadata, raw)
    record = dict(id=descriptor["id"], reference=z["reference"])
    if "approval" in metadata:
        record["approval"] = metadata["approval"]
    return record, z


def acquired(z):
    return {k: z[k] for k in ("interval_ma", "interval_mv", "raw_sha256", "metadata_sha256")}


def boxes(record, amp, d, volts, e):
    """Recheck every bound and its provenance before using its narrower interval."""
    raw = record["acquired"]
    fields(raw, ("interval_ma", "interval_mv", "raw_sha256", "metadata_sha256"))
    for k in ("raw_sha256", "metadata_sha256"):
        require(
            type(raw[k]) is str and re.fullmatch("[a-f0-9]{64}", raw[k]), "Invalid scope digest"
        )
    dig = raw["raw_sha256"]
    require(
        record["reference"].endswith(f" | waveform {dig} | calibration {raw['metadata_sha256']}"),
        "Different scope provenance",
    )
    if "approval" in record:
        require(record["approval"]["raw_sha256"] == dig, "Different approved waveform")

    def inside(pair, x, r):
        a, b = map(q, items(pair, 2))
        center, radius = enclosure(a, b)
        require(
            center == q(x) and radius <= r,
            "The recorded interval disagrees with its center or tolerance",
        )
        return a, b

    lower, upper = inside(raw["interval_ma"], amp, d)
    require(lower > 0, "Expected a positive impulse")
    values = tuple(
        inside(z, y, e) for z, y in zip(items(raw["interval_mv"], MAX), volts, strict=True)
    )
    return lower, upper, values


def impulse(folder, descriptor, spec):
    record, z = source_row(folder, descriptor, spec, "impulse")
    return dict(
        **record,
        current_ma=[z["current_ma"], *([0] * (len(z["drop_mv"]) - 1))],
        acquired=acquired(z),
        impulse_error_ma=z["current_error_ma"],
        drop_mv=z["drop_mv"],
        error_mv=z["error_mv"],
    )


def ordinary(record):
    """A file must provide the raw descriptor for any waveform-backed input."""
    require(type(record) is dict, "Expected a measurement record")
    ref = record.get("reference")
    require(
        "acquired" not in record
        and not (
            isinstance(ref, str)
            and re.search(r" \| waveform [0-9a-f]{64} \| calibration [0-9a-f]{64}$", ref)
        ),
        "Use the original waveform descriptor and calibration file for acquired intervals",
    )


def check_agent_inputs(message):
    """Data-only agents may submit ordinary readings. Raw paths stay local."""
    if isinstance(message, dict) and isinstance(message.get("args"), dict):
        data = message["args"]
        for name, key in (("spec", "history"), ("report", "readings")):
            entry = data.get(name)
            if isinstance(entry, dict) and isinstance(entry.get(key), list):
                for row in entry[key]:
                    if isinstance(row, dict):
                        ordinary(row)
    return message


def read_returns(path, spec, menu):
    """Replay timestamped reset traces from the operator's own manifest."""
    return expand_returns(path, read(path), spec, menu)


def expand_returns(path, doc, spec, menu):
    require(type(doc) is dict, "Expected a return file")
    if doc.get("format") != "fork.scope-returns/1":
        if "readings" in doc:
            for row in items(doc["readings"], 12):
                ordinary(row)
        return doc
    require(menu is not None, "Use a reset menu with declared readback errors")
    fields(doc, ("format", "parent", "readings"))
    from .portfolio import READINGS

    offers = {entry["id"]: entry for entry in menu["offers"]}
    rows = []
    for ref in items(doc["readings"], 12):
        if isinstance(ref, dict) and "scope" not in ref:
            ordinary(ref)
            rows.append(ref)
            continue
        record, z = source_row(Path(path).parent, ref, spec, "reset")
        offer = offers[record["id"]]
        if q(z["error_mv"]) > q(offer["error_mv"]) or q(z["current_error_ma"]) > q(
            offer["readback_error_ma"]
        ):
            record.update(abort="Acquired error exceeds the predeclared allowance")
        else:
            record.update(
                readback_ma=z["current_ma"], drop_mv=z["drop_mv"][0], acquired=acquired(z)
            )
        rows.append(record)
    return dict(format=READINGS, parent=doc["parent"], readings=rows)

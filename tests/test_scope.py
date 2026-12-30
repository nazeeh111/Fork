"""Raw export replay. No physical records or numerical packages required."""

from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, pairwise
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from fork import check_qualification, qualify, reduce_capture
from fork.io import q, read
from fork.scope import read_returns, upper
from fork.trace_files import read_job
from tools.scope_demo import generate

METADATA = dict(
    format="fork.scope/1",
    kind="reset",
    reference="Synthetic",
    source="synthetic",
    slot_ns=10,
    slots=1,
    start_ns=0,
    max_gap_ns=6,
    time_error_ns=0,
    slew_mv_per_ns=1,
    voltage_error_mv=0,
    current_error_ma="0.1",
)
CSV = b"time_ns,current_ma,drop_mv\n0,99,12\n2,3,1\n8,3,1\n10,99,22\n"


def direct(times, values, period, slope, error):
    # Enumerate all possible line intersections independently, including
    # ones above the visible envelope. Exact trapezoids between breakpoints.
    breaks = {F(0), period, *times}
    lines = [
        (k, y + error - k * t) for t, y in zip(times, values, strict=True) for k in (-slope, slope)
    ]
    for (a, b), (c, d) in combinations(lines, 2):
        if a != c and 0 < (x := (d - b) / (a - c)) < period:
            breaks.add(x)

    def cap(t):
        return min(y + error + abs(t - a) * slope for a, y in zip(times, values, strict=True))

    pts = sorted(breaks)
    return sum((b - a) * (cap(a) + cap(b)) / 2 for a, b in pairwise(pts)) / period


class Scope(TestCase):
    def test_nondeterministic_between_samples(self):
        z = reduce_capture(METADATA, CSV)
        # Equal readings do not establish a flat hold on voltage.
        self.assertEqual(list(map(F, z["interval_mv"][0])), [F("-0.3"), F("2.3")])
        self.assertEqual((z["outside_or_edge"], z["used"]), (2, [2]))
        z = reduce_capture(dict(METADATA, time_error_ns="0.2"), CSV)
        self.assertEqual(F(z["error_mv"]), F("1.5"))

    def test_cones_against_pairwise_intersections(self):
        rng = Random(101)
        for _ in range(42):
            rate = F(rng.randrange(5), 3)
            times = list(map(F, sorted(rng.sample(range(1, 60), 5))))
            y = [F(rng.randrange(-4, 5), 3) for _ in times]
            self.assertEqual(
                upper(times, y, F(60), rate, F(2)), direct(times, y, F(60), rate, F(2))
            )

    def test_reject_missing_or_inconsistent(self):
        for m, data, msg in (
            (dict(METADATA, max_gap_ns=5), CSV, "gap"),
            (METADATA, CSV.replace(b"8,3,1", b"8,3,18"), "slew"),
            (METADATA, CSV.replace(b"8,3,1", b"8,4,1"), "held"),
            (METADATA, CSV.replace(b"8,3,1", b"2,3,1"), "increasing"),
            (METADATA, CSV.replace(b"drop_mv", b"current_ma"), "header"),
            (METADATA, CSV.replace(b"8,3,1", b"8,3,nan"), "finite"),
            (dict(METADATA, kind="impulse", slots=2), CSV, "slot 2"),
        ):
            with self.assertRaisesRegex(ValueError, msg):
                reduce_capture(m, data)

    def test_zero_tail_and_permission(self):
        m = dict(METADATA, source="permissioned")
        with self.assertRaisesRegex(ValueError, "Approval"):
            reduce_capture(m, CSV)
        # Manufactured attestation-shaped input exercises the code path
        # only. No measurement, person, institution or signature is involved.
        m["approval"] = dict(
            local_permission="Synthetic fixture",
            quality_checked=True,
            raw_sha256=sha256(CSV).hexdigest(),
            calibration="Fake instrument",
        )
        reduce_capture(m, CSV)
        with self.assertRaisesRegex(ValueError, "different waveform"):
            reduce_capture(m, CSV + b" ")
        with self.assertRaisesRegex(ValueError, "forced zero"):
            reduce_capture(dict(METADATA, kind="impulse", slots=2), CSV + b"12,1,1\n18,1,1\n")

    def test_timestamped_chain(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            order = generate(p)
            s = read_job(p)
            a, m = read(p / "requirements.json"), read(p / "meters.json")
            self.assertEqual(qualify(s, a, menu=m), order)
            for name, status in (("linear", "verified"), ("loss", "counterexample")):
                d = order
                for j in (1, 2):
                    r = read_returns(p / f"{name}-{j}.json", s, m)
                    d = qualify(s, a, menu=m, previous=d, report=r)
                    z = check_qualification(s, a, d, menu=m, report=r)
                self.assertEqual(z["status"], status)
            path = p / "loss-wide.csv"
            path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
            with self.assertRaisesRegex(ValueError, "Different brief"):
                check_qualification(s, a, d, menu=m, report=read_returns(p / "loss-2.json", s, m))
            meter = p / "linear-precision.json"
            meter.write_bytes(meter.read_bytes().replace(b'"0.009"', b'"0.09"'))
            r = read_returns(p / "linear-1.json", s, m)
            stopped = qualify(s, a, menu=m, previous=order, report=r)
            self.assertEqual(
                (stopped["result"]["status"], stopped["result"]["spent"]), ("aborted", 1)
            )
            self.assertTrue(q(s["history"][0]["impulse_error_ma"]) > 0)

    def test_bad_metadata(self):
        with self.assertRaisesRegex(ValueError, "Check the declared source"):
            reduce_capture(dict(METADATA, source="lab"), CSV)
        with self.assertRaisesRegex(ValueError, "Mixed sources"):
            reduce_capture(dict(METADATA, approval={}), CSV)

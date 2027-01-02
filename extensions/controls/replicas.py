"""Independent exact check of Fork's two-replica example, using only the standard library.

Run python3 -B -S -m extensions.controls.replicas in the checkout.
Add --sweep for boundary and stress cases. No instrument is involved.

The calculation below never imports Fork. It is specific to the two simulated
profiles and the first five new reports. See replicas.md for the derivation.

SPDX-License-Identifier: MIT
"""

import argparse
import collections
import json
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

UNITS = ("C-3-2", "C-4-2")


def check(test, reason):
    if not test:
        raise ValueError(reason)


def read(file):
    return json.loads(file.read_bytes(), parse_float=str)


def cold(root):
    """Derive the slot-11 cold contact and check why the other slots cannot bind."""
    peak = []
    for j, name in enumerate(UNITS):
        job = root / name
        result = read(job / "verified/decision.json")["result"]
        test = read(job / "revisit.json")
        check(
            result["source"] == "synthetic"
            and F(test["read_ma"]) == 10
            and F(test["error_mv"]) == F(3, 1000)
            and [F(z) for z in test["retention"]] == [F(1, 10), F(9, 10)]
            and F(result["limit_mv"]) == 17
            and F(read(job / "requirements.json")["linear_through_ma"]) == 10,
            "The numerical contract changed",
        )
        prior = read(job / "probes.json")
        (ref,) = [p for p in prior["offers"] if p["id"] == "reference"]
        (reading,) = read(job / "prior-returns.json")["readings"]
        check(
            reading["id"] == ref["id"]
            and F(reading["contrast_mv"]) == F(5, 2)
            and [F(v) for v in ref["prefix_ma"]] == [35] * 15
            and F(ref["read_ma"]) == 10,
            "Other earlier reference",
        )
        reports = read(job / "verified/returns.json")["readings"]
        fixed = {"slot-12": 0, "slot-13": 0, "slot-14": 0}
        if j == 0:
            fixed["slot-15"] = F("0.022560865")
        check(
            len(reports) == len(fixed) and {r["id"]: F(r["contrast_mv"]) for r in reports} == fixed,
            "Other earlier observations",
        )
        currents = [F(z) for z in result["profile_ma"]]
        check(currents == [25] * 11 + [24] * 3 + [21 if not j else 7, 0], "Other profile")
        raw = (job / "verified/verified.csv").read_text().splitlines()
        check(
            raw == ["slot,current_ma"] + [f"{k},{x}" for k, x in enumerate(currents, 1)],
            "CSV mismatch",
        )
        law = result["cold_contact"]
        h = [F(x) for x in law["impulse_ohm"]]
        check(
            len(h) == 16
            and [[F(k), F(v)] for k, v in law["total_ma_mv"]]
            == [[0, 0], [F("25.09"), F("25.09") * h[0]]],
            "The impulse or static linear range changed",
        )
        v = [sum(h[t - i] * currents[i] for i in range(t + 1)) for t in range(16)]
        check(v == [F(z) for z in result["cold_upper_mv"]], "Cold convolution mismatch")
        # True contrast ceilings in microvolts at a 10 mA read. Slot 11 is left free.
        ceilings = [0] + [503] * 4 + [29] * 5 + [None] + [3] * 3 + [46, 0]
        for k, limit in enumerate(ceilings):
            if limit is not None:
                check(v[k] + currents[k] * F(limit, 10000) < v[10], "A competing peak exists")
        peak.append(v[10])
    check(peak[0] == peak[1], "Cold contacts differ at the deciding slot")
    return peak[0]


def predict(a, b, v):
    """Intersect two calibrated strips with a square and a 20 µV diagonal band."""
    a, b, v = F(a), F(b), F(v)
    low = [max(F(0), a - 3, b - 23), max(F(0), b - 3, a - 23)]
    high = [min(F(503), a + 3, b + 23), min(F(503), b + 3, a + 23)]
    if any(x > y for x, y in zip(low, high, strict=True)):
        return "inconsistent", []
    peaks = [(v + x / 400, v + y / 400) for x, y in zip(low, high, strict=True)]
    if max(x for x, _ in peaks) > 17:
        return "contact_failure", peaks
    if max(y for _, y in peaks) <= 17:
        return "covered", peaks
    return "still_exposed", peaks


def cases(limit, sweep):
    delta = F(1, 100 * limit.denominator)
    points = [(6, 6), (6, 25), (6, 26), (6, 33), (6, -4)]
    for edge in (limit - 3, limit + 3):
        points.extend((6, edge + k * delta) for k in (-1, 0, 1))
    if sweep:
        points.extend((6, y) for y in range(-4, 34))
        points.extend(
            (x, y)
            for x, y in [
                (0, 0),
                (-3, -3),
                (-3, 23),
                (-3, 24),
                (0, 26),
                (0, 27),
                (26, 26),
                (480, 506),
                (479, 506),
                (503, 503),
                (506, 506),
                (507, 507),
                (500, 474),
                (500, 473),
                (23, 19),
                (25, 20),
                (5, 32),
                (20, 46),
            ]
        )
        points += [(y, x) for x, y in points.copy()]
    return list(dict.fromkeys((F(x), F(y)) for x, y in points))


def run(sweep):
    with tempfile.TemporaryDirectory(prefix="fork-replica-") as folder:
        folder = Path(folder)
        app = folder / "fork-evidence.pyz"
        subprocess.run(
            [sys.executable, "-B", "-S", "-m", "extensions.build", "--out", app],
            cwd=Path(__file__).resolve().parents[2],
            check=True,
            timeout=5400,
        )

        def call(*args, expected=0):
            p = subprocess.run(
                [sys.executable, "-B", "-S", "-I", app, *args],
                text=True,
                capture_output=True,
                cwd=folder,
                timeout=1800,
            )
            check(
                p.returncode == expected,
                f"CLI exit {p.returncode}, expected {expected}. {p.stderr[-500:]}",
            )
            return p.stdout

        call("jobs", "fixtures")
        root = folder / "fixtures"
        v = cold(root)
        threshold = (17 - v) * 400
        print(f"Slot 11 cold contact {v} mV. True 10 mA contrast ceiling {threshold} µV.")
        print(f"With reading six fixed at 6 µV, coverage ends at {float(threshold - 3):.9f} µV.")
        print(
            f"The contact must exceed the limit above {float(threshold + 3):.9f} µV through 32 µV."
        )
        panel = ["panel"]
        for k in UNITS:
            panel += ["--job", k, root / k, root / k / "verified", "1"]
        panel += [
            "--basis",
            "Network C simulated replicas",
            "--budget",
            "7",
            "--slack-mohm",
            "50",
            "--spread-mohm",
            "2",
        ]
        plan = json.loads(call(*panel, "--out", "quote.json"))
        doc = read(root / "simulated/low.json")
        fields = [
            (row["job"], row["slot"], F(row["contrast_mv"]) * 1000) for row in doc["readings"]
        ]
        check(
            fields == [(UNITS[0], i, 6) for i in range(6, 12)] + [(UNITS[1], 11, 6)],
            "Unexpected initial reports",
        )
        check(
            [(z["job"], z["slot"]) for z in plan["proposed"]] == [(j, k) for j, k, _ in fields]
            and plan["minimum_cost"] == 7,
            "Other plan",
        )
        counts = collections.Counter()
        trials = cases(threshold, sweep)
        for i, (a, b) in enumerate(trials, 1):
            label, peaks = predict(a, b, v)
            for row, y in zip(doc["readings"][-2:], (a, b), strict=True):
                row.update(
                    contrast_mv=str(y / 1000), reference="Independent synthetic boundary check"
                )
            file = folder / f"observations-{i}.json"
            with file.open("x") as stream:
                json.dump(doc, stream)
            z = json.loads(
                call(
                    *panel,
                    "--using",
                    "quote.json",
                    "--returns",
                    file,
                    "--gate",
                    expected=int(label != "covered"),
                )
            )
            check(
                z["status"] == label and z["spent"] == 7,
                f"Disagreement at {a} and {b} µV, got {z['status']}, expected {label}",
            )
            if peaks:
                for unit, (lo, hi) in zip(UNITS, peaks, strict=True):
                    block = z["by_job"][unit]
                    check(
                        F(block["minimum_peak_at_contact_mv"]) == lo
                        and F(block["peak_upper_mv"]) == hi,
                        f"Interval mismatch at {a} and {b} µV for {unit}",
                    )
            counts[label] += 1
            if i % 10 == 0:
                print(f"Checked {i} of {len(trials)}", flush=True)
        print(
            "Exact peak ranges, decision and process exit agree for",
            len(trials),
            "synthetic cases.",
        )
        print(json.dumps(dict(sorted(counts.items()))))
        print("This checks the supplied simulation at fixed cold contacts only.")


def main():
    parser = argparse.ArgumentParser(
        description="Cross-check exact decisions on two synthetic workloads."
    )
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="Include all integer seventh readings from -4 to 33 µV, exchanged roles and saturation cases.",
    )
    args = parser.parse_args()
    run(args.sweep)


if __name__ == "__main__":
    main()

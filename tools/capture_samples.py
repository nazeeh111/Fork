"""Build small authorized data import fixtures and verify byte-bound conversion."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from fork.check import display
from fork.ingest import ingest
from fork.io import q, read, require, write
from tools.cases import ROOT, archive_rows


def artifacts(base, generate):
    for name in ("rail", "cell"):
        root = base / name
        design = read(ROOT / "examples" / name / "design.json")
        evidence = read(ROOT / "examples" / name / "evidence.json")
        tones = list(dict.fromkeys(x["channel"].split(".")[0] for x in evidence["observations"]))
        spec = dict(
            format="fork.capture/1",
            condition=design["condition"],
            source=evidence["source"],
            tones=tones,
        )
        if name == "cell":
            rec = archive_rows("development")["g00-r00"][1]
            lines = [
                "frequency_hz,re_mohm,im_mohm",
                *(
                    ",".join(rec[j][k] for k in ("frequency_hz", "re_mohm", "im_mohm"))
                    for j in (0, 30, 40)
                ),
            ]
            spec.update(
                encoding="csv",
                reference="Published BIT-EIS g00-r00, pilot subset. MIT.",
                systematic_mohm="0.32",
            )
        else:
            vals = {o["channel"]: q(o["value"]) for o in evidence["observations"]}
            z0 = 50000
            lines = [
                "! Synthetic pilot. Converted from the declared rail readings.",
                "# Hz S RI R 50",
            ]
            for tone in sorted(tones, key=design["plant"]["tones_hz"].get):
                r, x = (vals[tone + "." + k] for k in ("re", "im"))
                d = (r + z0) ** 2 + x * x
                s1 = (r * r + x * x - z0 * z0) / d
                s2 = 2 * z0 * x / d
                lines.append(
                    f"{design['plant']['tones_hz'][tone]} {display(s1, digits=18)} {display(s2, digits=18)}"
                )
            spec.update(
                encoding="s1p",
                reference="Calculated 50 ohm S11 from synthetic rail",
                systematic_mohm="0.39",
                reflection_disc="0.00000039",
            )
        raw = ("\n".join(lines) + "\n").encode()
        spec["sha256"] = hashlib.sha256(raw).hexdigest()
        converted = ingest(design, spec, raw)
        path = root / ("pilot." + spec["encoding"])
        if generate:
            write(path, raw)
            write(root / "capture.json", spec)
            write(root / "converted.json", converted)
        require(
            read(root / "converted.json") == converted
            and read(root / "capture.json") == spec
            and path.read_bytes() == raw,
            "Capture changed",
        )
        for a, b in zip(converted["observations"], evidence["observations"], strict=True):
            require(
                a["channel"] == b["channel"] and abs(q(a["value"]) - q(b["value"])) < q("1e-10"),
                "Conversion changed the pilot",
            )
        print(name, len(converted["observations"]), converted["observations"][0])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "examples/capture")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    artifacts(a.folder, a.generate)

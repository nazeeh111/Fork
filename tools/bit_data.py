"""Export numerical BIT-EIS rows without executing serialized code."""

from __future__ import annotations

import argparse
import csv
import io
from decimal import Decimal
from pathlib import Path

from fork.io import write
from tools.read_bit import COMMIT, SHA, read_archive


def export(source, out):
    d = read_archive(source)
    e, meta = d["eis"], d["info"]
    group = {"development": [], "assessment": [], "separate": []}
    index = []
    for i, cell in enumerate(meta["cell_serial"]):
        key = "separate"
        if i < 21:
            if cell.endswith("-1"):
                key = "development"
            elif cell.endswith("-2"):
                key = "assessment"
            else:
                raise ValueError("Missing cell suffix")
        for j, temp in enumerate(e["temperature/C"][i]):
            run = f"g{i:02}-r{j:02}"
            frequencies = e["frequency/Hz"][i][j]
            index.append(
                dict(
                    run=run,
                    cell=cell,
                    kind=meta["cell_type"][i],
                    temperature_C=temp,
                    soc=d["soc"][i],
                    soh=d["soh"][i],
                    split=key,
                    points=len(frequencies),
                )
            )
            for k, (f, r, minus_im) in enumerate(
                zip(frequencies, e["real/ohm"][i][j], e["-imag/ohm"][i][j], strict=True)
            ):
                group[key].append(
                    (
                        run,
                        k,
                        str(f),
                        format(Decimal(str(r)) * 1000, "f"),
                        format(-Decimal(str(minus_im)) * 1000, "f"),
                    )
                )
    for name, rows in group.items():
        txt = io.StringIO()
        csv.writer(txt, lineterminator="\n").writerows(
            [["run", "index", "frequency_hz", "re_mohm", "im_mohm"], *rows]
        )
        write(out / (name + ".csv"), txt.getvalue().encode())
    write(
        out / "index.json",
        dict(
            format="fork.bit/1",
            license="MIT",
            upstream="https://github.com/linzk-bit/bit-eis-vary-temperature-dataset",
            commit=COMMIT,
            source_sha256=SHA,
            runs=index,
        ),
    )
    print(len(index), "spectra", {k: len(v) for k, v in group.items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    export(args.archive, args.directory)

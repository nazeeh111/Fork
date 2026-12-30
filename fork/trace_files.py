"""Small, explicit exchange tables for a synchronous one-port job."""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path

from .io import encode, q, read, require, sha, write
from .trace import parse
from .trace_check import check


def table(path, header, maximum):
    p = Path(path)
    require(
        not p.is_symlink() and p.is_file() and p.stat().st_size < 4_000_000,
        "Missing or oversized local CSV",
    )
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, strict=True)
        require(next(rows, []) == list(header), "Expected columns " + ",".join(header))
        data = []
        for r in rows:
            require(
                len(data) < maximum and len(r) == len(header),
                "Check row count and CSV column count",
            )
            data.append(r)
    require(data, "Empty trace")
    return data


def indexed(path, header):
    data = table(path, ("slot", *header), 128)
    require(
        all(row[0] == str(j) for j, row in enumerate(data, 1)),
        "Use consecutive slots starting at one",
    )
    return data


def read_job(path):
    source = Path(path)
    if source.is_dir():
        source = source / "spec.json"
    job = read(source)
    require(
        type(job) is dict and type(job.get("history")) is list,
        "Provide a job object with a history array",
    )
    folder = source.parent
    if job.get("load_ma") == "load.csv":
        job["load_ma"] = [row[1] for row in indexed(folder / "load.csv", ("current_ma",))]
    from .scope import ordinary

    for i, row in enumerate(job["history"]):
        ordinary(row)
        if "scope" in row:
            from .scope import impulse

            job["history"][i] = impulse(folder, row, job)
        elif "csv" in row:
            name = row.pop("csv")
            require(
                isinstance(name, str) and re.fullmatch("[a-zA-Z0-9_-]{1,64}[.]csv", name),
                "Use a sibling capture CSV with a simple file name",
            )
            require("current_ma" not in row and "drop_mv" not in row, "Supply one capture source")
            data = indexed(folder / name, ("current_ma", "drop_mv"))
            row.update(current_ma=[s[1] for s in data], drop_mv=[s[2] or None for s in data])
    parse(job)
    return job


def csv_data(header, rows):
    stream = io.StringIO(newline="")
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(header)
    out.writerows(rows)
    return stream.getvalue().encode()


def decimal(value):
    """Use a terminating decimal when possible. Never round a command."""
    x = q(value)
    digits = 1
    for n in range(19):
        if digits % x.denominator == 0:
            raw = str(abs(int(digits * x))).zfill(n + 1)
            number = raw[:-n] + "." + raw[-n:] if n else raw
            return ("-" if x < 0 else "") + number
        digits *= 10
    return str(x)


HEADER = ("proof_sha256", "test", "slot", "command_ma", "delivered_ma", "drop_mv")


def sheet(certificate):
    parent = sha(certificate)
    for j, d in enumerate(certificate["result"]["plan"]["requests"], 1):
        for i, v in enumerate(d["current_ma"], 1):
            yield (parent, j, i, decimal(v), "", "")


def capture(certificate, path, reference=None, approval=None):
    if Path(path).suffix != ".csv":
        require(reference is None and approval is None, "Provide approval inside a JSON report")
        return read(path)
    require(reference is not None, "Supply a local --reference for the returned CSV")
    raw = table(path, HEADER, 128 * 128)
    expected = list(sheet(certificate))
    require(len(raw) == len(expected), "Incomplete acquisition")
    data = []
    for row, issue in zip(raw, expected, strict=True):
        require(
            row[:3] == list(map(str, issue[:3])) and q(row[3]) == q(issue[3]),
            "Different proof, test order or issued current",
        )
        if issue[2] == 1:
            data.append(dict(delivered_ma=[], drop_mv=[]))
        data[-1]["delivered_ma"].append(row[4])
        data[-1]["drop_mv"].append(row[5] or None)
    result = dict(
        format="fork.trace-observation/1",
        parent=sha(certificate),
        reference=reference,
        captures=data,
    )
    if approval:
        result["approval"] = read(approval)
    return result


def save(folder, entries):
    """Preflight every destination before writing any new file."""
    path = Path(folder)
    require(not path.is_symlink(), "Use a real directory")
    for key, value in entries.items():
        dest = path / key
        require(not dest.is_symlink(), "Output link refused")
        if dest.exists():
            data = value if isinstance(value, bytes) else encode(value)
            require(dest.is_file() and dest.read_bytes() == data, "Use a fresh output directory")
    for key, value in entries.items():
        write(path / key, value)


def bundle(directory, spec, certificate, extra=None):
    r = check(spec, certificate)
    outputs = {"spec.json": spec, "certificate.json": certificate}
    if "interval" in r:
        header = ["slot", "load_ma", "low_model_mv_round_down", "high_model_mv_round_up"]
        if r["metric"] == "peak_mv":
            header.append("certified_upper_mv")
        rows = []
        for j, u in enumerate(spec["load_ma"]):
            values = [u, r["light_mv"][j], r["heavy_mv"][j]]
            if r["metric"] == "peak_mv":
                values.append(r["per_target_upper"][j])
            rows.append([j + 1, *map(decimal, values)])
        outputs["bounds.csv"] = csv_data(header, rows)
    if r["plan"]["requests"]:
        outputs["request.csv"] = csv_data(HEADER, sheet(certificate))
    if extra:
        outputs.update(extra)
    save(directory, outputs)


def save_repair(where, ask, doc):
    data = {"requirements.json": ask, "retime.json": doc}
    result = doc["result"]
    if result["status"] == "verified":
        data["revised.csv"] = csv_data(
            ("slot", "current_ma"), [[i, decimal(v)] for i, v in enumerate(result["current_ma"], 1)]
        )
    save(where, data)

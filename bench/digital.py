"""Risk of quantizing a real-valued proof and price of a replacement readout."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from fork.adc import check_digital, search
from fork.io import read, require, sha, write
from tools.cases import ROOT

from .clocked import DEST as CLOCK
from .firmware import DEST as FIRST
from .firmware import PIN as CLOCK_PIN
from .firmware import READINGS, challenges, expectations, host

PLAN = ROOT / "research/digital-plan.json"
PIN = "2dc7c040e9912fa5a83b314c36fe553ae833a78fc58a1279d85fc6fd5bcc9e75"
DEST = ROOT / "results/digital"


def run(folder, *, make=False, native=False):
    require(sha256(PLAN.read_bytes()).hexdigest() == PIN, "Changed ADC question")
    inputs = read(CLOCK / "assignments.json")
    archive = read(CLOCK / "readings.json")
    require(sha(inputs) == CLOCK_PIN and sha(archive) == READINGS, "Changed input study")
    first = read(FIRST / "summary.json")
    logs = {}
    verdicts = []
    payload = []
    batch = []
    for j, (key, entry) in enumerate(sorted(inputs["assignments"].items())):
        pilot = read(CLOCK / "plans" / (key + ".json"))
        require(sha(pilot) == entry["proof"], "Pilot changed")
        output = folder / key
        if make and not (output / "receipt.json").exists():
            doc, code = search(pilot["spec"], pilot["clock"])
            write(output / "filter.h", code)
            write(output / "receipt.json", doc)
        doc = read(output / "receipt.json")
        code = (output / "filter.h").read_bytes()
        r = check_digital(
            pilot["spec"], pilot["clock"], doc, code, quantum_uv=1000, full_scale_uv=5000000
        )
        vectors = list(challenges(key, doc["integer"], {}))
        answers = list(expectations(doc["clock"], doc["integer"], vectors))
        verdicts.extend(answers)
        if native:
            batch.append((key, doc["integer"], code))
            payload.extend(f"{j} {len(c)} {' '.join(map(str, c))}\n" for c in vectors)
        older = first["rows"][key]
        prior = read(FIRST / key / "contract.json")
        require(
            sha(prior) == older["contract"]
            and older["quantum_uv"] == prior["contract"]["kernel"]["quantum_uv"],
            "Changed unquantized source",
        )
        different = doc["integer"] != prior
        change = r["by_tick"] - r["nominal_tick"]
        kind = (
            ("delay_proved" if r["earliest_tick_lower"] > r["nominal_tick"] else "delay_unproved")
            if change > 0
            else ("new_filter" if different else "unchanged")
        )
        logs[key] = dict(
            receipt=sha(doc),
            action=kind,
            exact=r["exact"],
            maximum_delay_ticks=change,
            original_steps=entry["taps"],
            new_steps=r["ticks"],
            cases=len(answers),
        )
        if make:
            print(key, r["earliest_tick_lower"], r["by_tick"], kind, flush=True)
    rows = [x for key, x in logs.items() if key != "model"]
    if native:
        host(batch, payload, verdicts)
    doc = dict(
        format="fork.adc-study/1",
        plan=PIN,
        rows=logs,
        checks=len(verdicts),
        expectations=sha256(bytes(verdicts)).hexdigest(),
        summary=dict(
            n=len(rows),
            outcomes=dict(Counter(d["action"] for d in rows)),
            exact=sum(r["exact"] for r in rows),
            added_ticks=sum(r["maximum_delay_ticks"] for r in rows),
            total_taps=sum(len(r["new_steps"]) for r in rows),
        ),
    )
    if make:
        write(folder / "summary.json", doc)
    require(sha(read(folder / "summary.json")) == sha(doc), "ADC record changed")
    print(doc["summary"], doc["checks"], flush=True)
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--native", action="store_true")
    a = p.parse_args()
    run(a.folder, make=a.generate, native=a.native)

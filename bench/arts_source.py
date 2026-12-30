"""Counterfactual measurements from ARTS-Lab, CC BY-SA 4.0.

An assignment receives reference and pilot microvolts alone. The prefix
replay can request indices 2 through 9. A separate gauge supplies index 10.
Restarts retain all detected starts even when later rows are censored.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256

from fork.io import read, require
from tools.cases import ROOT
from tools.read_arts import DIR, names, rows

PLAN = ROOT / "research/arts-plan.json"
PLAN_HASH = "a0aece1c1e1fa135d16f7d5e841d164ad9869022f5285018d9928d7cbf654e4d"


@dataclass(frozen=True)
class Pulse:
    name: str
    n: int
    start: int
    terminal: int
    _column: tuple

    @property
    def key(self):
        return self.name.split("_processed", 1)[0] + f"-p{self.n:02d}"

    @property
    def cell(self):
        return self.name.split("_", 1)[0]

    def _uv(self, i):
        if i >= self.terminal:
            return None
        return round(Decimal(self._column[i]) * 1_000_000)

    def pilot(self):
        return self._uv(self.start - 1), self._uv(self.start)

    def read(self, index):
        require(type(index) is int and 2 <= index <= 9, "Cannot read the endpoint")
        return self._uv(self.start + index - 1)

    def target(self):
        return self._uv(self.start + 9)


def observe(records, name):
    it = iter(records)
    header = next(it)
    require(header == ["current", "voltage", "temperature", "soc"], "Unexpected ARTS record")
    column = []
    last = None
    start = None
    spans = []
    count = 0
    lengths = []
    background = None
    for i, r in enumerate(it):
        require(len(r) == 4, "Invalid ARTS row")
        amp = float(r[0])
        if amp < -1.22 and last is not None and abs(last) < 0.2:
            require(start is None, "Overlapping onset")
            start = i
        if start is not None and amp > -1.22:
            spans.append((start, i))
            start = None
        if background is None and -1.22 <= amp < -0.75:
            background = i
        if background is not None and not -1.22 <= amp < -0.75:
            lengths.append(i - background)
            background = None
        last = amp
        count += 1
        column.append(r[1])
    if start is not None:
        spans.append((start, count))
    trace = tuple(column)
    pulses = [Pulse(name, i, a, b, trace) for i, (a, b) in enumerate(spans, 1)]
    audit = dict(
        rows=count,
        starts=len(pulses),
        background_541=lengths.count(541),
        censored=sum(t - s < 10 for s, t in spans),
        lengths=[t - s for s, t in spans],
    )
    return pulses, audit


def register():
    require(sha256(PLAN.read_bytes()).hexdigest() == PLAN_HASH, "Changed ARTS plan")
    require(
        sha256((DIR / "index.json").read_bytes()).hexdigest() == read(PLAN)["source_index_sha256"],
        "Changed upstream ARTS sources",
    )
    return names()


def records():
    for name in register():
        yield name, *observe(rows(name), name)


if __name__ == "__main__":
    totals = {}
    for name, group, meta in records():
        print(group[0].key if group else name, meta, flush=True)
        for k in ("rows", "starts", "background_541", "censored"):
            totals[k] = totals.get(k, 0) + meta[k]
    print(totals)

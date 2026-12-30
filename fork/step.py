"""Specification and independent checking for one extra sample on a step response.

Verification never solves a root or consults a fitted response. Each offered test
is justified by globally valid polynomial inequalities or an explicit pair of
possible networks. See research/pulse.md for the physical model and scope.
"""

from __future__ import annotations

from dataclasses import replace

from .check import check, display
from .io import Q, encode, fields, items, label, natural, plain, q, require, sha, words
from .model import build, program
from .proof import replay


class Step:
    """Compile the physical coordinate system once from an external input pin."""

    def __init__(self, spec):
        fields(
            spec,
            (
                "format",
                "id",
                "source",
                "condition",
                "reference",
                "period_ms",
                "horizon",
                "rest_mv",
                "pilot_mv",
                "minimum_mv",
                "pilot_error_mv",
                "target_error_mv",
                "guard_mv",
                "actions",
                "budget",
            ),
            ("approval",),
        )
        require(spec["format"] == "fork.pulse/1", "Unknown step-response input")
        self.spec = plain(spec)
        self.n = natural(spec["horizon"])
        self.period = natural(spec["period_ms"])
        self.budget = natural(spec["budget"], zero=True)
        require(3 <= self.n <= 32, "Use 3 to 32 sample intervals")
        self.rest = q(spec["rest_mv"])
        self.limit = self.rest - q(spec["minimum_mv"])
        self.guard = q(spec["guard_mv"])
        self.error = q(spec["target_error_mv"])
        radius = q(spec["pilot_error_mv"])
        require(
            self.guard > self.error >= 0 and radius >= 0,
            "Guard must exceed endpoint error. Use nonnegative errors",
        )
        pilot = self.rest - q(spec["pilot_mv"])
        self.l, self.h = max(Q(0), pilot - radius), pilot + radius
        self.p = self.limit - self.guard + self.error
        self.f = self.limit + self.guard - self.error
        self.actions = {}
        for a in items(spec["actions"], 32, allow_empty=True):
            fields(a, ("step", "cost", "permitted", "error_mv", "reason"))
            j = natural(a["step"])
            require(1 < j < self.n and j not in self.actions, "Use distinct intermediate steps")
            require(type(a["permitted"]) is bool and q(a["error_mv"]) >= 0, "Invalid action")
            natural(a["cost"])
            words(a["reason"])
            self.actions[j] = a
        self.allowed = tuple(
            sorted(
                (j for j, a in self.actions.items() if a["permitted"]),
                key=lambda j: (self.actions[j]["cost"], j),
            )
        )
        # Build also checks provenance including permission for each physical source.
        self.data = self.inputs()
        self.model = build(**self.data)

    def inputs(self, sample=None, *, projection=False):
        s = self.spec
        n = self.n
        target = f"d{n}"
        keys = sorted({1, n, *self.actions})
        group = dict(
            id="relax",
            stage=0,
            span=[0, 1],
            cap=max(1, self.h),
            response={f"d{k}": [[1] * k, [1]] for k in keys},
        )
        blocks = [group]
        offset = Q(0)
        if self.error and not projection:
            offset = -self.error
            blocks.append(
                dict(
                    id="discrepancy",
                    stage=0,
                    span=[0, 0],
                    cap=2 * self.error,
                    response={target: [[1], [1]]},
                )
            )
        assumptions = [
            f"Fixed load step. Nominal interval {self.period} ms. Compare drop at index {n} to reference {self.rest} mV.",
            "Each step response is a nonnegative mixture of 1 + x + ... + x^(k-1) on 0 <= x <= 1, including resistance and drift.",
            "The error on each recorded drop covers reference, sensor, timing, excitation and omitted mechanisms. All combinations are allowed.",
            "The internal decision concerns the indexed endpoint only. No permission to run or continue a physical test.",
        ]
        design = dict(
            format="fork.design/1",
            id=label(s["id"]),
            condition=s["condition"],
            assumptions=assumptions,
            plant=dict(kind="rational", channels=[f"d{k}" for k in keys], blocks=blocks),
        )
        claim = dict(
            format="fork.claim/1",
            kind="linear",
            limit=self.limit,
            resolution=2 * self.guard,
            weights={target: 1},
            offset=offset,
            unit="mV",
        )
        budget = dict(
            format="fork.budget/1",
            unit="credits",
            limit=self.budget,
            actions=[
                dict(
                    id=f"sample-{j}",
                    cost=a["cost"],
                    permitted=a["permitted"],
                    reason=a["reason"],
                    error={f"d{j}": a["error_mv"]},
                )
                for j, a in sorted(self.actions.items())
            ],
        )
        lower = min(self.l, self.h)
        obs = dict(channel="d1", value=(lower + self.h) / 2, error=(self.h - lower) / 2)
        evidence = dict(
            format="fork.evidence/1",
            source=s["source"],
            reference=s["reference"],
            condition=s["condition"],
            observations=[obs],
            trials=[],
        )
        if "approval" in s:
            evidence["approval"] = s["approval"]
        if sample is not None:
            fields(sample, ("step", "mv", "reference", "question"), ("approval",))
            j = natural(sample["step"])
            require(sample["question"] == sha(s), "Observation belongs to a different question")
            trial = dict(
                action=f"sample-{j}",
                reference=sample["reference"],
                values={f"d{j}": self.rest - q(sample["mv"])},
            )
            if "approval" in sample:
                trial["approval"] = sample["approval"]
            evidence["trials"].append(trial)
        return plain(dict(design=design, claim=claim, evidence=evidence, budget=budget))

    @property
    def trivial(self):
        if self.h < 0:
            return "inconsistent"
        if self.l > self.p and self.n * self.h < self.f:
            return "both_margins_impossible"
        if self.l > self.p:
            return "pass_margin_impossible"
        if self.n * self.h < self.f:
            return "failure_margin_impossible"
        return None

    def problems(self, step):
        """Max early drop in the pass class and max negative drop in the fail class."""
        require(step in self.allowed and not self.trivial, "No paired projection for this request")
        m = build(**self.inputs(projection=True))
        k = m.channels.index(f"d{self.n}")
        w = tuple(Q(c == f"d{step}") for c in m.channels)

        def sub(lo, hi, goal):
            bound = (k, (lo + hi) / 2, (hi - lo) / 2)
            return program(replace(m, claim=w, evidence=(*m.evidence, bound), offset=Q(0)), goal)

        return sub(Q(0), self.p, "max"), sub(self.f, self.n * self.h, "min")


def decision(case, rows):
    """Determine price from independent kernel checks. A failed proof never counts."""
    require(
        type(rows) is list and len(rows) == (0 if case.trivial else len(case.allowed)),
        "Missing measurement proof",
    )
    minimum = None
    selected = None
    pending = False
    comparison = []
    for key, row in zip(() if case.trivial else case.allowed, rows, strict=True):
        fields(row, ("step", "pass", "fail"))
        require(natural(row["step"]) == key, "Different measurement menu")
        left, right = case.problems(key)
        x, u, _ = replay(left, row["pass"])
        y, v, _ = replay(right, row["fail"])
        require(
            all(z is not None for z in (x, u, y, v)),
            "Proof needs two feasible responses and universal bounds",
        )
        a = case.actions[key]
        radius = 2 * q(a["error_mv"])
        if -v - u > radius:
            outcome = "separates"
            if minimum is None and not pending:
                minimum = a["cost"]
                selected = key
        elif abs(x + y) <= radius:
            outcome = "overlap"
        else:
            outcome = "unresolved"
            pending = True
        comparison.append(
            dict(
                step=key,
                cost=a["cost"],
                status=outcome,
                pass_drop_upper_mv=display(u, up=True),
                fail_drop_lower_mv=display(-v),
                guaranteed_clearance_mv=display(-v - u - radius),
                common_report_mv=str(case.rest - (x - y) / 2) if outcome == "overlap" else None,
            )
        )
    status = case.trivial
    if status:
        minimum = 0 if status != "inconsistent" else None
    elif minimum is None:
        status = "unresolved" if pending else "indistinguishable"
    elif minimum > case.budget:
        status = "over_budget"
    else:
        status = "request"
    return plain(
        dict(
            status=status,
            minimum=minimum,
            step=selected if status == "request" else None,
            nominal_time_ms=case.period * selected if status == "request" else None,
            comparisons=comparison,
            budget=case.budget,
            guard_mv=case.guard,
            question=sha(case.spec),
            scope="At most one permitted reading. Separates two guarded classes only. Test zero margin with the separate endpoint certificate. No physical authorization.",
        )
    )


def check_plan(spec, document):
    fields(document, ("format", "proof", "result"))
    require(document["format"] == "fork.pulse-plan/1", "Unknown pulse plan")
    validated = decision(Step(spec), document["proof"])
    require(
        encode(document["result"]) == encode(validated),
        "Proposed sample or minimum cost does not replay",
    )
    return validated


def check_endpoint(spec, receipt, sample=None):
    """The ordinary Fork kernel also checks the full unguarded projection."""
    s = Step(spec)
    return check(receipt, **s.inputs(sample))

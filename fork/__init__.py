"""Public API. Checking an artifact does not require a numerical optimizer."""

# Bind after the submodule has loaded so that importing fork.check later
# cannot replace the public callable with a module object.
from .check import check as check

__version__ = "0.4.0"
__all__ = [
    "check",
    "check_carryover",
    "check_qualification",
    "check_retime",
    "check_revisit",
    "check_shape",
    "check_trace",
    "check_work",
    "history_models",
    "qualify",
    "reduce_capture",
    "retime_load",
    "revisit",
    "shape_bounds",
    "verify",
    "verify_carryover",
    "verify_trace",
    "work_plan",
]


def verify(design, claim, evidence, budget, **options):
    """Compute and independently replay a conditional decision on four JSON objects."""
    from .engine import verify as run

    return run(design, claim, evidence, budget, **options)


def shape_bounds(spec):
    """Bound an increasing concave response and price a future observation."""
    from .shape import solve

    return solve(spec)


def check_shape(spec, certificate):
    """Check a shape receipt without calling a searcher."""
    from .shape_check import check

    return check(spec, certificate)


def work_plan(spec, *, example=None):
    """Synthesize a lower-peak finite-work experiment and replay its bounds."""
    from .work_design import plan

    return plan(spec, example=example)


def check_work(spec, certificate):
    """Independently check every lag and physical obstruction in a work plan."""
    from .work_check import check

    return check(spec, certificate)


def verify_trace(spec, *, rounds=4):
    """Generate a checkable transient bound and measurement plan."""
    from .trace_flow import trace as synthesize

    return synthesize(spec, rounds=rounds)


def check_trace(spec, certificate):
    """Check a transient proof on the whole spectrum without SciPy."""
    from .trace_check import check

    return check(spec, certificate)


def retime_load(spec, certificate, ask):
    """Search for a charge-preserving schedule."""
    from .trace_flow import dispatch

    return dispatch("retime", dict(spec=spec, certificate=certificate, ask=ask))


def check_retime(spec, certificate, ask, document):
    """Replay a latency lower bound and any certified schedule."""
    from .retime import check

    return check(spec, certificate, ask, document)


def qualify(spec, ask, *, menu=None, report=None, previous=None):
    """Price a range extension or a portfolio of fixed reset tests."""
    if menu is not None:
        from . import portfolio

        return portfolio.run(spec, ask, menu, report=report, previous=previous)

    from .qualification import run

    return run(spec, ask, report=report, previous=previous)


def check_qualification(spec, ask, document, *, menu=None, report=None):
    """Replay a qualification against externally held inputs and any returns."""
    if menu is not None:
        from . import portfolio

        return portfolio.check(spec, ask, menu, document, report=report)

    from .qualification import check

    return check(spec, ask, document, report=report)


def verify_carryover(
    spec, ask, base, probes, *, menu=None, report=None, returns=None, previous=None
):
    """Challenge a cold release with a mixture of recovery times."""
    from .carryover_search import run

    return run(
        spec, ask, base, probes, menu=menu, report=report, returns=returns, previous=previous
    )


def check_carryover(spec, ask, base, probes, document, *, menu=None, report=None, returns=None):
    """Check a fixed revision and all purchased contrast measurements."""
    from .carryover import check as replay

    return replay(spec, ask, base, probes, document, menu=menu, report=report, returns=returns)


def revisit(
    spec, ask, base, fixture, *, menu=None, report=None, prior=None, returns=None, previous=None
):
    """Select matched prefixes under weaker assumptions about hidden memory."""
    from .reassessment_search import run

    return run(
        spec,
        ask,
        base,
        fixture,
        menu=menu,
        report=report,
        prior=prior,
        returns=returns,
        previous=previous,
    )


def check_revisit(
    spec, ask, base, fixture, document, *, menu=None, report=None, prior=None, returns=None
):
    """Replay matched calibration, its minimum test count and its paid history."""
    from .reassessment import check as replay

    return replay(
        spec, ask, base, fixture, document, menu=menu, report=report, prior=prior, returns=returns
    )


def history_models(
    spec, ask, base, setup, decision, *, menu=None, report=None, returns=None, prior=None
):
    """Compile a replayable counterexample pair from checked external evidence."""
    from .witness import build

    return build(
        spec, ask, base, setup, decision, menu=menu, report=report, returns=returns, prior=prior
    )


def reduce_capture(metadata, raw):
    """Bound slot means from local calibrated CSV bytes."""
    from .scope import reduce_capture as reduce_waveform

    return reduce_waveform(metadata, raw)

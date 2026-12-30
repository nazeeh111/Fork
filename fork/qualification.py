"""End-to-end qualification. Replay depends only on exact arithmetic and the supplied job."""

from __future__ import annotations

from .calibration import check as check_price
from .calibration import observe
from .io import encode, fields, plain, require, sha
from .retime import check as check_retime
from .trace_check import check as check_trace

FORMAT = "fork.qualification/1"


def scheduling(ask):
    fields(ask, ("max_delay_slots", "finish_slot", "peak_ma", "quantum_ma", "linear_through_ma"))
    return {k: v for k, v in ask.items() if k != "linear_through_ma"}


def evaluate(spec, ask, blocks, report):
    fields(blocks, ("trace", "revision", "price"))
    parent = blocks["trace"]
    decision = check_trace(spec, parent)
    k = scheduling(ask)
    if "interval" not in decision:
        require(
            blocks["revision"] is None and blocks["price"] is None and report is None,
            "No viable calibration",
        )
        return dict(
            status=decision["status"],
            original=decision["status"],
            request=None,
            reason=decision.get("reason", "Review the initial evidence and model before planning."),
        )
    revision = check_retime(spec, parent, k, blocks["revision"]) if blocks["revision"] else None
    price = check_price(spec, parent, ask, blocks["price"])
    details = dict(
        original=decision["status"],
        original_interval_mv=decision["interval"],
        linear_only_delay_slots=revision["minimum_delay_slots"] if revision else None,
        linear_only_peak_mv=revision.get("peak_bound_mv") if revision else None,
        charge_pc=revision["total_pc"] if revision else None,
        minimum_command_ma=price.get("minimum_command_ma"),
        request=None,
        scope="Conditional qualification of a rescheduled current profile. Mean voltage only. Exact current readback and a convex excess drop above the stated range. No actuation.",
    )
    if report is not None:
        seen = observe(spec, parent, ask, blocks["price"], report)
        status = seen["status"]
        out = dict(**details, status=status, observation=seen)
        if status == "verified":
            out.update(verified_profile_ma=seen["current_ma"], peak_bound_mv=seen["worst_bound_mv"])
        elif status == "counterexample":
            repair = seen["recovery"]
            if repair and repair["status"] == "verified":
                out.update(
                    status="verified",
                    verified_profile_ma=repair["current_ma"],
                    peak_bound_mv=repair["peak_bound_mv"],
                )
        return plain(out)
    out = dict(**details, status=price["status"])
    if price.get("request"):
        out["request"] = dict(**price["request"], parent=sha(blocks["price"]))
    elif price["status"] == "no_test":
        out.update(
            status="verified",
            verified_profile_ma=price["schedule_ma"],
            peak_bound_mv=price["peak_mv"],
        )
    elif "reason" in price:
        out.update(reason=price["reason"])
    return plain(out)


def check(spec, ask, document, *, report=None):
    fields(document, ("format", "question", "requirements", "reading", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["question"] == sha(spec)
        and document["requirements"] == sha(ask)
        and document["reading"] == (sha(report) if report is not None else None),
        "Different input, load, laboratory constraints or returned reading",
    )
    result = evaluate(spec, ask, document["proof"], report)
    require(encode(result) == encode(document["result"]), "Modified qualification or request")
    return result


def run(spec, ask, *, report=None, previous=None):
    """Call locally with plain JSON data. No network access or hardware command."""
    if previous is not None:
        require(report is not None, "Supply a completed reading or use qualify-check")
        before = check(spec, ask, previous)
        require(before["status"] == "request", "Previous decision did not issue this request")
        blocks = previous["proof"]
    else:
        from .calibration_search import propose as calibrate
        from .trace_flow import dispatch, trace

        k = scheduling(ask)
        parent = trace(spec)
        blocks = dict(trace=parent, revision=None, price=None)
        if "interval" in parent["result"]:
            blocks["price"] = calibrate(spec, parent, ask)
            if len(spec["load_ma"]) <= 64 or blocks["price"]["result"]["status"] != "unresolved":
                blocks["revision"] = dispatch("retime", dict(spec=spec, certificate=parent, ask=k))
    return dict(
        format=FORMAT,
        question=sha(spec),
        requirements=sha(ask),
        reading=sha(report) if report is not None else None,
        proof=blocks,
        result=evaluate(spec, ask, blocks, report),
    )

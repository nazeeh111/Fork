"""Offline evidence included in the source tree. No upstream files or optimizer required."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from bench import current_compare, current_score, current_study, ringing
from fork.io import require

from . import new_claims, qualification_cases, transient_examples


def verify(*, full=False, spice=False):
    new_claims.verify()
    qualification_cases.case()
    qualification_cases.spice(run=spice)
    transient_examples.run(spice=spice)
    current_study.replay()
    current_compare.compare()
    from bench.common_outcomes import run as common

    common()
    current_score.score()
    ringing.execute()
    from . import reset_cases

    reset_cases.verify(full=full, spice=spice)
    from . import carryover_cases

    carryover_cases.verify(full=full)
    if full and spice:
        with TemporaryDirectory() as d:
            recording = Path(d) / "new.json"
            current_score.rerun(current_study.DEST, recording)
            # The new rounded, simulated observations must support the same decisions.
            current_score.score(simulation=recording)
            from bench.scope_replay import replay

            imported = replay(recording)
            print(
                "Replayed",
                len(imported["records"]),
                "reset waveforms. Widest voltage interval in mV",
                float(imported["maximum_width_mv"]),
                flush=True,
            )
    import sys

    require(
        "scipy" not in sys.modules and "numpy" not in sys.modules,
        "An optimizer entered the independent replay",
    )


if __name__ == "__main__":
    verify()

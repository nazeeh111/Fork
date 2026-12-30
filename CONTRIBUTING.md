# Contributing to Fork

Start with a design claim that two plausible systems disagree on. State the operating condition, observable channels, error units, interventions and what an inconclusive result means. Include a compatible passing example, a failing one, a contradictory record and a deliberately misleading coarse approximation.

For a new apparatus use the [thermal integration](integrations/thermal.py) as the small starting point. Keep simulator proposals separate from the standard-library checker. A positive mass model needs a physical justification for nonnegative weights and independent variation. For a new proof type document the trusted assumptions, exact algebra, failure modes and a test that recomputes the digest of a falsified claim.

## Local checks

- `python -m unittest discover -s tests -t . -v` runs the dependency-appropriate suite. Install the package first to include numerical search.
- `python -B -S -m tools.verify_release --examples` checks the public source tree without a network call or numerical optimizer.
- After [restoring the upstream inputs](docs/reproduce.md), `python -B -S -m tools.verify_release --full` checks the locked comparisons and proof records. Add `--lean` or `--spice` with the optional tools installed.
- `ruff check fork bench integrations tools tests paper` and `ruff format --check fork bench integrations tools tests paper` check the source.

Record a new study in a new directory. Do not overwrite registered measurements or replace a difficult test. Report missing data and refusals. Do not attach private logs, raw lab files, CAD, identifying photos or instrument addresses. The protocol requires separate evidence of consent, custody and calibration before treating a lab record as a permitted measurement.

The package has no network service. If reporting a bug in the checker, give the smallest synthetic receipt that reproduces it, the expected and actual outcomes, interpreter version and the exact checking command.



## Contributing a verification case

For time-domain equipment start with the [burst job](examples/accelerator) and a **synthetic** measurement export. Include a small input that exposes a failure and a neighboring case that the checker must refuse. Keep raw captures local. Document the reason for each bound, the operating regime, hold and reset semantics, what can change when a job moves, and the meaning of each cost. Include an exact check using `python -B -S`. Treat the ability to predict a particular measured trace and the ability to prove a conditional claim as separate outcomes.

A useful issue contains a minimal reproducer, source revision, actual output, expected physical consequence and the assumption that needs review. Check for adapted data restrictions before sharing a receipt. For reproducibility cite the software commit and the applicable upstream measurement sources. See [the attribution guide](docs/reproduce.md#sources-and-rights).

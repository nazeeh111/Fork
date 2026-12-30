# From a voltage claim to a checked C monitor

Use Fork when the question is **what is the earliest defensible observation** under explicit assumptions. A paid measurement can turn out to have been unnecessary for a particular unit. Compare against fixed early samples before treating a worst-case policy as a throughput improvement. See the [cold-cell results](../results/pulse/findings.md) and [transfer study](../results/leaf/findings.md).

## Run the complete synthetic case

From the repository root, use Python 3.11 or later. The following replay uses only the standard library. For the standalone file, first use `python3 fork.pyz example work/start`, replace `python3 -m fork` with `python3 fork.pyz` and use `work/start/step` as the input folder.

```sh
p=examples/step
python3 -m fork pulse-plan "$p/spec.json"
python3 -m fork pulse-decide "$p/spec.json" --certificate "$p/decision.json"
python3 -m fork monitor "$p/spec.json" --certificate "$p/stream.json" \
    --samples "$p/stream-passing.json"
python3 -m fork monitor "$p/spec.json" --certificate "$p/stream.json" \
    --clock-certificate "$p/clock.json" --samples "$p/clock-failing.json"
python3 -m fork compile-check "$p/spec.json" "$p/clock.json" "$p/integer" \
    --quantum-uv 1000
```

The synthetic 3770 mV reference and 3430 mV pilot are fixed. One extra observation among the original four choices needs 4 seconds from onset to distinguish the clear classes. Under a different sensor permission, even a continuous record may be identical through 3101.5625 ms. Two readings by 3125 ms suffice. On the half-second clock the exact earliest deadline is 3500 ms, with two fixed readings at ticks 4 and 7. The controller sees a signed linear combination of drops.

Regenerate instead of replaying with NumPy and SciPy installed. Add `--circuits work/rc --simulate` to the monitor command for a separate ngspice replay of both intrinsic responses. No instrument receives instructions.

```sh
python3 -m fork monitor "$p/spec.json" --out work/monitor.json --clock work/clock.json
python3 -m fork compile "$p/spec.json" work/clock.json work/firmware --quantum-uv 1000
python3 -m fork compile-check "$p/spec.json" work/clock.json work/firmware --quantum-uv 1000
```

A search limit can leave a gap. A valid proof can have different numerical multipliers on another optimizer. If the clock cannot be proved earliest, fixed-count optimality is withheld. The upper and lower time bounds remain separate.

## Declare the right claim

Start with [the synthetic input](../examples/step/spec.json). All times are relative to load onset. A tick is one `period_ms`. Index 1 is the pilot and `horizon` is the endpoint. Voltage fields are in millivolts. Numeric strings denote exact rationals. The indexed claim is a lower floor on **recorded voltage**. A common reference turns this into an upper bound on drop.

| Command | Evidence permission in the mathematical question | Guarantee |
|---|---|---|
| `pulse-plan` | At most one additional permitted entry of `actions` | Least proved price to distinguish both clear classes |
| `pulse-decide` | Same menu | Separate prices for detecting all strong failures, accepting all strong passes, and doing both |
| `pulse` | Pilot alone or a single receipt-bound `--sample` | Ordinary endpoint enclosure and verdict at the original limit |
| `monitor` | A separate hypothetical stream at all times after the pilot | Lower and upper times for clear-class separation |
| `monitor --clock` | A hypothetical instrument with all pilot-period ticks before the target | Earliest proved clock tick, then minimum fixed count if both bounds match |
| `compile` | Already proved real-valued clock filter | Checked integer approximation or no filter |
| `quantize` | All post-pilot codes on the same clock with specified ADC step | Replanned integer filter, possible code tree, proved earliest tick or a bracket |

These are different contracts. An advisory analysis of a hypothetical stream never changes an authorized laboratory menu. Clock and stream analyses use the pilot error as the uniform intermediate radius. The one-reading menu uses the individual action errors. A delay proof covers adaptive access to the entire permitted prefix. A minimum fixed count concerns schedules chosen before any new reading.

For the supplied limit of 3200 mV and guard of 100 mV, the two clear classes are endpoints at least 3300 mV and at most 3100 mV. They can both be impossible. The no-test answer means the **margin task** needs no information. It can leave the exact threshold entirely unresolved. Recheck a reading against the original specification with `pulse-check`.

```python
from fork.io import read, sha
from fork.pulse import plan, endpoint
from fork.step import check_plan, check_endpoint

spec = read("examples/step/spec.json")
request = check_plan(spec, plan(spec))
assert request["step"] == 8
reading = dict(question=sha(spec), step=8, mv="3300",
               reference="Synthetic example at four seconds")
receipt = endpoint(spec, reading)
result = check_endpoint(spec, receipt, reading)
assert result["status"] == "ambiguous"
```

A real pilot needs `source: permissioned` and its local `approval`. Each additional physical reading needs its own acceptance under the [capture policy](import.md). Do not label a new laboratory acquisition as archive. Keep the actual timestamps, checksums and calibration record. Fork cannot authenticate those assertions.

## Sensor precision and readout

The compiler takes a reference and pilot in whole microvolts, one-based tick numbers, integer codes, and a sensor range. It tries dyadic coefficients and proves error and signed accumulator bounds. Specify both `--quantum-uv` and `--full-scale-uv` to pin your instrument. The default span is 0 through 5,000,000 µV. Omitting the code step in `compile` searches an illustrative finite menu. `quantize` defaults to a 1000 µV step. Recheck at the same settings.

A code is within half a step of the reading before this additional rounding. The existing residual must include acquisition, timing, model and reference error. Saturation is forbidden. If clipping, stale timing, prior polarization, thermal response, non-constant current or another unmodeled effect invalidates the assumptions, discard the classification. All generated headers are specialized to a particular pilot. There is no universal threshold for a population of cells.

| C return | Meaning |
|---:|---|
| −1 | Input contract violated |
| 1 | Clear pass excluded |
| 2 | Clear failure excluded |
| 3 | Both clear classes excluded |

Return codes are bit masks on the two margin classes. No return authorizes a release, an actuator command or continued loading. A software integration must also validate the physical operating point, clock origin and external permission. The C function cannot detect a misreported physical value or a sensor that silently clips.

## The integer example

This retrospective pilot comes from [Kollmeyer's public recordings](../data/pulse/README.md). Check the digital plan and a separately derived reduction.

```sh
python3 -m fork quantize-check examples/codes/spec.json examples/codes/clock.json \
    examples/codes/digital
python3 -m fork score-check results/short/spec.json results/short/certificate.json \
    --header results/short/filter.h
python3 -m tools.short_score --native
```

The original tree's interface validates four codes. Its splits and nonzero weights use only ticks 2 and 5. The shorter rule takes those two inputs directly. The score is twice the later code minus the earlier one. A result at least 3256 excludes a clear failure. A lower result excludes a clear pass. The [proof](../research/score.md) includes three concrete lower-bound witnesses and an example where the programs differ between the margins. The short certificate verifies the arithmetic and weight optimum. The timing lower bound is a separate check run by `tools.short_score`. This reduction is a studied instance, not a claim that the compiler automatically returns the lightest implementation for every pilot.

## Agent operations

For `fork agent` send one JSON object per line. Each operation takes `spec`. Optional arguments are in parentheses.

| Operation | Additional arguments |
|---|---|
| `pulse-plan` / `pulse-plan-check` | none / `document` |
| `pulse-decide` / `pulse-decide-check` | none / `document` |
| `pulse` / `pulse-check` | (`sample`) / `receipt`, (`sample`) |
| `monitor` / `monitor-check` | (`scale`) / `doc` |
| `clock` / `clock-check` | `stream` / `doc` |
| `clock-monitor` | `doc`, a checked clock record. Returns a filter in stream form. |
| `monitor-read` | `doc`, `stream`. The latter holds `question`, `artifact` and `voltage_mv` by tick. |
| `compile` / `compile-check` | `clock` / `clock`, `document`, `header` |
| `quantize` / `quantize-check` | `clock` / `clock`, `bundle` |
| `score-check` | `certificate` |

The last three rows also accept `quantum_uv` and `full_scale_uv`. All operations are side-effect free. The sender is responsible for binding every response to its original input, retaining the result and asking an authorized custodian before taking any action. See [the telemetry derivation](../research/stream.md) and [the decision rules](acceptance.md).

# Will the next pulse still pass?

A one-shot calibration can be correct and still miss a loss that appears only after repeated use. Fork can challenge a verified schedule, price an additional test and check an independently supplied return. With very limited assumptions, it can identify the exact prefixes of the workload that need repeating. Every operation is local and advisory.

## One concrete decision

Four identical pulses look safe at 3 mV from rest. Each slot must stay below or at 3.5 mV. A pair of inexpensive measurements protects against every individual recovery rate. A mixture of two rates still defeats the pair. Fork supplies both a failing response and a proof of the least sufficient purchase for the declared family. The example is synthetic.

```sh
job=examples/carryover
python3 -B -S -m fork carryover "$job" --out work/memory/order
python3 -B -S -m fork carryover-check "$job" work/memory/order/decision.json
```

The default inputs are `spec.json`, `requirements.json`, the checked `cold.json`, the original `cold-reading.json` and `probes.json`. The decision is pinned to all of them. It rules out the cheap pair `short + spaced` and prices `short + train` at three credits. One issued order gives three current sequences in `request.json`. The terminal drops of those arms supply **one contrast**. Only the next acquisition is requested.

```sh
python3 -B -S -m fork carryover "$job" --using work/memory/order/decision.json \
  --returns "$job/first.json" --out work/memory/next
python3 -B -S -m fork carryover "$job" --using work/memory/next/decision.json \
  --returns "$job/memory.json" --out work/memory/held
```

The higher reading leaves a possible failure at slot three. For a contrasting result use `quiet.json` instead of `memory.json` with a fresh output location. A pair of zero observations qualifies the four pulses under a 3.12 mV bound. `conflict.json` is outside the measurement model.

## Run both compatible models outside Fork

```sh
job=examples/carryover
python3 -B -S -m fork carryover-check "$job" "$job/memory-decision.json" \
  --returns "$job/memory.json" --models work/witness
python3 -I -B -S fork/predict.py work/witness/models.json
python3 -I -B -S fork/predict.py work/witness/models.json --current-ma 3 3 1 3
python3 -B -S -m fork carryover-check "$job" "$job/memory-decision.json" \
  --returns "$job/memory.json" --check-models work/witness
```

The folder holds the [model format](../examples/carryover/pair.json) and `predictions.csv`. The predictor uses only the standard library. It can run on a second machine with just the local data file and [predict.py](../fork/predict.py). Its CSV uses integer fractions to preserve exactness. For the original four holds the third-slot predictions are 3 and 807/100 mV. Both explanations obey the previous contrasts. Changing the third hold to 1 mA yields 1 and 269/100 mV there. This is extrapolation within a fixed pair. The overall model class is larger.

The same export works with `revisit-check` on a decision carrying a failure witness. Each exported response shares a checked cold kernel. The compiler constructs either a monotone curve on a mixed state, a finite bank of decays with continuous ramps, or a table of independent history responses. Both examples can fail when observations already force excessive loss at the upper cold response. Check `disagree_on_claim`. A model export requires the original measurements and a counterexample. Use `--gate` on the checked schedule when deciding whether to proceed. The standalone predictor cannot authorize one.

In Python, `fork.history_models` takes the same original inputs, `setup` in place of the probes or fixture, and the `decision`. The agent operation is `history-models`. Use `from fork.predict import simulate` and `simulate(pair, [3, 3, 1, 3])` for the currents and two exact response sequences.

## A smaller question after a hold

A large response to a test waveform need not occur during actual use. A separate fixture can repeat just the prefix that matters. This command replays the earlier decision and the original reports. It asks for three holds at 3 mA, then a read at 1 mA, with the two control arms spelled out in the order.

```sh
job=examples/carryover
run_fork_revisit() {
  local verb="$1"
  shift
  python3 -B -S -m fork "$verb" "$job" --fixture "$job/followup.json" \
    --prior "$job/memory-decision.json" --prior-returns "$job/memory.json" \
    "$@"
}
run_fork_revisit revisit --out work/memory/follow
run_fork_revisit revisit --using work/memory/follow/decision.json \
  --returns "$job/matched-low.json" --out work/memory/pass --gate
run_fork_revisit revisit-check work/memory/pass/decision.json \
  --returns "$job/matched-low.json" --profile work/memory/pass/verified.csv --gate
```

The function above uses Bash or Zsh. The checked-in `memory-decision.json` is the held decision from the first workflow. Replacing `matched-low.json` with `matched-high.json` in a new output directory blocks the release. The high return of 0.30 mV excludes both original examples. The broader family still has feasible explanations, and both newly exported examples exceed the ceiling. No paid observation can be edited or dropped when supplying the next one. Retain the entire cumulative return and the original data with a separate custodian. A digest cannot by itself establish that an operator reported the true history or has permission.

## Two prices that answer different questions

```sh
python3 -B -S -m fork revisit examples/carryover
python3 -B -S -m fork revisit examples/carryover --fixture examples/carryover/independent.json
python3 -B -S -m fork revisit examples/carryover --fixture examples/carryover/favorable.json
```

- In `ordered` mode the last prefix covers the other two. This requires a justified ordering of stress for **every** allowed retention.
- In `independent` mode different above-band histories may have unrelated losses. All three slots need evidence. The number of acquired tests can be smaller after a conflicting return.
- `service_fraction` is the fraction of remaining voltage headroom a reference response can consume. The default example asks for service up to half. Raising the fraction to 0.8 makes a guarantee impossible with this meter. An optional purchase might still settle the case.
- With `try_remaining` true, Fork can buy a still unused test within the same separate budget if a favorable continuation exists. It states the lowest **possible** further cost and rechecks on every actual return. The `hypothetical_returns` field is a mathematical witness. Never supply it as measured data. Each matched slot is eligible once. A paid attempt can fail. Only `verified` with the correct external inputs can clear `--gate`.

## Synthesize a pulse instead of listing a menu

```sh
python3 -B -S -m fork carryover examples/carryover \
  --probes examples/carryover/fixture.json --out work/memory/charge
python3 -B -S -m fork carryover examples/carryover --probes examples/carryover/fixture.json \
  --using work/memory/charge/decision.json --returns examples/carryover/packed.json \
  --out work/memory/charge-pass --gate
```

When **every** grid prefix within the declared range is permitted, Fork can optimize the waveform. The least sufficient conditioning history is 3 then 4 mA, with a 1 mA read. Total incremental charge over all three arms is 16,000 pC. All strategies using at most 15,800 pC per acquisition can miss the fourth-pulse failure. A smaller authorized action set needs an explicit [list](../examples/carryover/probes.json).

## Inspect an archived workload

Replay one of the 61 previously qualified histories from [the delayed-response study](../results/carryover/README.md). In D-2-3, the service plan uses four matched contrasts. The next two are conditional opportunities, each separately justified after the last return. All voltage readings here are numerical.

```sh
case_dir=work/replay-D
python3 -B -S -m tools.history_case D-2-3 --out "$case_dir"
recheck_history_step() {
  local dir="$case_dir/step-$1"
  shift
  python3 -B -S -m fork revisit-check "$case_dir" "$dir/decision.json" \
    --menu "$case_dir/menu.json" --prior "$case_dir/prior.json" \
    --prior-returns "$case_dir/prior-returns.json" --returns "$dir/returns.json" "$@"
}
recheck_history_step 04 --check-models "$case_dir/step-04/pair"
python3 -I -B -S fork/predict.py "$case_dir/step-04/pair/models.json"
recheck_history_step 06 --profile "$case_dir/step-06/verified.csv" --gate
```

Run `python3 -B -S -m tools.history_case D-2-3 --model independent` to remove transfer between histories. Other IDs come from [the price records](../results/carryover/orders.json). A null record did not pass the earlier cold stage. A case with no previous contrast has no `prior-returns.json`, so omit that flag. The portable application includes the small synthetic starter cases. This larger workflow uses the source checkout.

## Bring another job

1. Obtain a verified decision with [qualify](trace.md). Keep its exact schedule fixed. Pass the original folder, `--base PATH/decision.json` and the original `--reading FILE`. If you used a fixed meter list also pass `--menu FILE`. Raw histories or returns from the older stage must remain available. Omit `--reading` if a cold measurement was unnecessary.
2. Supply an independent permission envelope. Start from the [list](../examples/carryover/probes.json), [charge fixture](../examples/carryover/fixture.json) or [matched prefixes](../examples/carryover/revisit.json). Change `slot_ns`, the limits, clock assumptions and errors to the actual values. `permitted` must reflect an external decision. A prior reset grant never automatically authorizes a longer waveform. Matched grants can restrict the allowed one-based read `slots`. Every offer in a discrete list also needs its own permission.
3. A contrast consists of the final mean drop of the combined arm minus the final means of the conditioning-only and read-only arms. Start every arm from the same state. Require exact held currents and a calibrated absolute error budget for the difference including offsets, drift, integration and timing. The model assumes the instantaneous additional loss equals present current times a nonnegative resistance determined by past inputs. If a hold, reset or authorization fails, return `abort` instead of `contrast_mv` with the appropriate reference and keep the attempt charged. These interfaces do not infer contrast tolerances from an instrument export.
4. Use `source: permissioned` for laboratory work. Include the local `approval` attestation on every real reading as in the [evidence contract](trace.md). Keep all raw waveforms, parent records and identifying material private. An independent custodian checks calibration, raw digest and trajectory-level permission. The verification program does not authenticate the attestation. See the [laboratory protocol](trace-protocol.md).
5. To reuse prior contrasts, set `reuse_prior` true and supply the prior terminal carryover decision, its matching `--probes` and `--prior-returns`. A mismatch blocks replay. For new measurements use `--returns` and the immediately preceding `--using`. A new decision folder must not contain stale exports. `--gate` returns 0 only for a verified profile, 1 for other valid outcomes and 2 for malformed inputs.

**Interpretation.** An unseen history can be arbitrarily bad under these model classes. A request never establishes that conditioning or a read will be safe. Require separate protection for each arm including the conditioning trajectory, or refuse to attempt it. Bounds are for a fixed revision and mean slot drop only. The [research notes](../research/carryover.md) and [history argument](../research/revisit.md) specify every implication.

## Python and agents

```python
from pathlib import Path
from fork import verify_carryover, check_carryover, revisit, check_revisit
from fork.io import read
from fork.trace_files import read_job

folder = Path("examples/carryover")
inputs = dict(spec=read_job(folder), ask=read(folder/"requirements.json"),
              base=read(folder/"cold.json"), report=read(folder/"cold-reading.json"))
probes = read(folder/"probes.json")
order = verify_carryover(**inputs, probes=probes)
check_carryover(**inputs, probes=probes, document=order)
fixture = read(folder/"revisit.json")
matched = revisit(**inputs, fixture=fixture)
check_revisit(**inputs, fixture=fixture, document=matched)
```

Agent operations are `carryover`, `carryover-check`, `revisit` and `revisit-check` in the [JSON-lines interface](engineering.md). Use `prior={"probes": ..., "document": ..., "returns": ...}` for earlier experiments. The first `report` refers to the original cold test. The new `returns` refers to contrasts. Inputs to Python must already be trustworthy. For waveform-backed evidence, re-read the original local files independently.

The menu implementation accepts eight offers. Conditioning synthesis accepts at most 64 prefix slots, and matching accepts at most 127. The exact search can stop with `unresolved` at resource limits. Preserve inconclusive outcomes. [Full results and limitations](../results/carryover/README.md)

# Choose the instrument and check the schedule

Start with a load proposal, a measured impulse, a limit on mean drop, and a list of allowed one-slot tests. Fork can certify whether the tests cover the job even if the delivered current readback is imperfect. An operator controls the lab. This workflow creates evidence and advisory requests only.

## Try both outcomes on a CPU

From a source checkout, Python 3.11 or later suffices. These examples are synthetic. Use a new directory for each decision.

```sh
job=examples/dual-range
menu="$job/meters.json"
python3 -B -S -m fork qualify "$job" --menu "$menu" --out work/meters/order
python3 -B -S -m fork qualify-check "$job" work/meters/order/decision.json --menu "$menu"
```

The [prior pulse](../examples/dual-range/spec.json) has a single unknown amplitude between 0.98 and 1 mA. One delivery must explain **both** voltages. Five units of work arrive at once. The 3.6 mV ceiling requires moving two into the following slot.

| Test | Cost | What one test leaves open |
|---|---:|---|
| Precision at 2.03 mA | 1 | A sharp increase before 3 mA could still defeat slot one. |
| Wide at 3.06 mA | 2 | A smaller increase could already defeat slot two. |
| Both | 3 | Every compatible linear core can be served. A measurement can still expose nonlinear loss. |
| Reference at 3.01 mA | 9 | Enough by itself, but more expensive. |
| Unavailable loan | 1 | Permission was explicitly denied. Fork excludes it. |

The next allowed test is in `request.json`. Each new folder contains a `return-template.json` while a test is outstanding. Keep previous entries and append the one new reading. An independently held copy of the job, recorded values and meter contract is needed for checking. A hash alone cannot establish custody.

```sh
for branch in linear loss
do
  python3 -B -S -m fork qualify "$job" --menu "$menu" \
    --using work/meters/order/decision.json --reading "$job/$branch-1.json" \
    --out "work/meters/$branch-1"
  python3 -B -S -m fork qualify "$job" --menu "$menu" \
    --using "work/meters/$branch-1/decision.json" --reading "$job/$branch-2.json" \
    --out "work/meters/$branch-2"
done
python3 -B -S -m fork qualify-check "$job" work/meters/linear-2/decision.json \
  --menu "$menu" --reading "$job/linear-2.json" \
  --profile work/meters/linear-2/verified.csv --gate
```

The linear branch verifies `3, 2` mA with peak mean drop at most 3.53922 mV. The loss branch produces a compatible curve on which at most 400 of 500 pC get through by the deadline. No qualified CSV is emitted on this branch. A smaller test alone need not identify which mechanism is present.

The flag `--profile` compares the complete exported CSV to the proven schedule, byte for byte. Without that flag the verifier checks the schedule in the certificate. With `--gate` only a verified revised schedule exits 0. A pending or unsuccessful decision exits 1. Invalid evidence exits 2. The gate is a software result, never permission to operate hardware.

## Find out if a delay would help

```sh
job=examples/accelerator
python3 -B -S -m fork tradeoffs "$job" --menu "$job/meters.json" --out work/meters/delays.json
python3 -B -S -m fork tradeoffs-check "$job" work/meters/delays.json --menu "$job/meters.json"
```

With these illustrative prices, allowing an extra 100 ns of deferral reduces the minimum sufficient purchase from two credits to one. Completion stays at slot ten and charge at 9,900 pC. The saved proof covers **all** integer delay allowances. The submitted brief remains at three slots. Only its owner can change it.

Two diagnostics help if no test plan suffices. The first grants perfect readout at the largest guaranteed exposure. The second permits operation at the design peak assuming the entire response is linear. If even one admissible linear core defeats every schedule under that relaxation, more instrument accuracy cannot guarantee the job. A different delivery range can matter when the first relaxation fails but the second succeeds.

## Supply a permitted menu

Keep the [load and job contract](trace.md). Add a separate JSON file following [meters.json](../examples/dual-range/meters.json). The job sets overall command limits, a time budget in slots, and a common reset overhead. For the menu route each acquisition starts from rest and lasts one slot. Up to twelve entries may be listed. This route prices only those entries. Without `--menu`, `qualify` instead solves for the required calibration range with exact current readback.

| Field | Interpretation |
|---|---|
| `unit`, `budget` | Name and nonnegative integer allowance for acquisition costs. Include handling and setup in each price. |
| `id`, `reason`, `permitted` | Unique offer, reason and explicit authorization. The fixture must also be permitted. |
| `command_ma` | Requested positive held current from reset. It must respect the fixture peak, command grid and jump limit. |
| `delivery_ma` | Absolute deviation of true current from the command. |
| `readback_error_ma` | Separate absolute uncertainty of the reported current relative to the actual delivery. |
| `error_mv` | Total absolute uncertainty in the reported mean voltage. Include acquisition and numerical reduction error. |
| `cost` | Positive integer cost of this attempt. An abort also costs that amount. |

The fixture bounds the allowed delivery tolerance and voltage error. A test whose worst delivery cannot exceed the known band adds no guaranteed exposure. `result.excluded` lists exclusions. The returned plan minimizes worst-case credits within the slot limit. If the plan is over budget no purchase is issued. Use `result.opponents` to inspect the common reports and constructed adverse response curves. A signed or ringing case can require SciPy to find a proposal. The independent checker uses standard Python only.

Use `source: "permissioned"` for a new laboratory job. Every physical history and each physical return needs an `approval` object naming the local permission and calibration, recording affirmative QC and the original SHA-256 digest. See [the protocol](trace-protocol.md) before acquisition. A real operator must separately verify the apparatus, reset and exposure constraints. Keep the raw files local. Simulated and archive cases cannot include a fabricated permission record.

For an interrupted acquisition use `{"id":"precision","reference":"local trial record","abort":"operator stop"}` in place of the numeric entry, with approval for a real record. Keep the charge. Contradictory observations halt qualification. Altered histories invalidate the earlier decision. If delivery and meter tolerances do not intersect or no common response can fit all observations, `inconsistent` signals a need to revisit the model or the measurement chain.

## Use Python or an engineering agent

```python
from pathlib import Path
from fork import check_qualification, qualify
from fork.io import read
from fork.trace_files import read_job

job = Path("examples/dual-range")
spec = read_job(job)
ask = read(job / "requirements.json")
menu = read(job / "meters.json")
order = qualify(spec, ask, menu=menu)
first = read(job / "linear-1.json")
next_order = qualify(spec, ask, menu=menu, previous=order, report=first)
decision = check_qualification(spec, ask, next_order, menu=menu, report=first)
assert decision["request"]["id"] == "wide"
```

The [agent interface](engineering.md) accepts `qualify` and `qualify-check` with the same named arguments, replacing the certificate argument by `document`. For cost curves use `tradeoffs` with `spec`, `ask` and `menu`, then `tradeoffs-check` with `document` as well. Supply plain numeric observations in agent messages. File paths and self-asserted waveform reductions are refused. Use the local CLI to check raw manifests. Ordinary JSON decoding with duplicate keys can be ambiguous. Use `fork.io.loads` or the built-in CLI.

[Timestamped input](waveforms.md) · [The price theorem](../research/menu.md) · [Independent controls](../results/reset/README.md)

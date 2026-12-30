# Recover net input work with a lower-peak fixture

Use this task when a current source can emit **signed triangular pulses** but the meter returns only total input work. For held current and slot voltages use [the trace interface](trace.md). Work includes energy left in storage. A bound on this quantity does not establish heat, temperature rise, peak voltage or component lifetime.

## Reproduce the 40 mA proposal

```sh
p=examples/work
python3 -B -m fork work "$p/spec.json" --out work/plan.json
python3 -B -S -m fork work-check "$p/spec.json" "$p/certificate.json"
python3 -B -S -m fork work-read-check "$p/spec.json" "$p/certificate.json" \
  "$p/pass/reports.json" "$p/pass/readout.json"
python3 -B -S -m fork work-stress-check "$p/spec.json" "$p/certificate.json" \
  "$p/pass/reports.json" "$p/pass/readout.json" "$p/pass/finite.json" --slope 10
```

Two deliberately constructed 196-slot probes recover the target within 0.299 pJ for every permitted stationary linear port. The result is checked at all lags. The test price excludes an existing 49-slot calibration. Each new reading has weight 1/8. With a 0.30 pJ clear margin, 392 new slots are necessary and sufficient. This exact claim concerns separating the two margins. A particular report can still leave the 245 pJ limit undecided.

The linear readout for the first simulated cable is 230.274 to 230.872 pJ. A passive extra voltage law that switches on above 10 mA and rises at 10 ohms can deliver the same permitted histories yet reach 248.497 pJ. At that slope the largest proved uniform amplitude on a four-decimal grid is 0.9932. With no upper slope bound the factor falls to 0.25.

![Two limited-peak drives with complete lag cancellation](../assets/drive.svg)

The workload is a selected example. At the same peak and acquisition time a scaled signed replay has a 4.784 pJ radius. The coded pair uses 16 times its squared current. At equal total squared current, equal duration and fixed 1.196 pJ report error, both optimal radii are 4.784 pJ. [Proof and limits](../research/work.md) · [Control schedules](../results/work/parity.json)

## Price a signed block generator

```sh
b=examples/work/prices/3
python3 -B -S -m fork work-check "$b/spec.json" "$b/certificate.json"
python3 -B -S -m fork work-attack-check "$b/spec.json" "$b/certificate.json" \
  "$b/six-seven/attempt.json" "$b/six-seven/attack.json"
```

The design consists of 16 triangular slots. Each acquisition is a sequence of signed copies of the normalized design. Each copy may be silent or have gain between one half and one in magnitude. The meter reads once after the sequence. Reset costs ten slots. The optimal price for the 3 pJ guard is 244 charged slots. A proposed 228-slot portfolio admits physically realizable ports reaching 287 and 293 pJ. They agree within the declared measurement boxes. The proof addresses every cheaper deterministic adaptive plan, including continuously chosen allowed gains. [Seven-block construction](../research/seven.md)

## Submit a new problem

Start with a [complete question](../examples/work/spec.json). Set the controller peak in mA and slot length in ns. A signed entry r means one triangle of height r times the controller peak, reaching its maximum halfway through the slot and returning to zero. The target may exceed the controller range. Trim zero padding from the target ends. Limits, margins and readout errors are in pJ. The per-trial error is the fixed term plus the stated per-slot term times the full length. Reset costs credits but contributes no readout noise.

- `all_signed` admits every sequence within the amplitude and length constraints. Search uses a bounded library of constructions. Its valid lower proofs range over continuous controls.
- `replay` permits full copies of the peak-scaled design at bounded signed gains. `polarity` can require a minimum magnitude on any active block. Both require a whole number of blocks in `max_slots`.
- `listed` prices explicit waveforms with permissions and optional additional charges. The selection loop uses counterexample cuts. A finite list of witnesses alone cannot justify an arbitrary-waveform lower bound.
- `drift_ohm` permits a series change repeated at the same slot after every reset. It cannot represent arbitrary unrelated drift across runs. Add `max_squared_sum` to limit a trial’s integrated squared drive under the specified template when available.

There are at most 256 slots, 24 historical observations and 16 listed candidates. Use short rational or decimal strings. All runs must start from the same zero state. Use an explicitly authorized action family and retain the reason. The program never runs a physical test. New permissioned historical rows and return reports need local calibration and approval attestations as specified in [the recording guide](trace-protocol.md).

A purchase appears only in `result.buy`. The timetable in `proof.batch` may be a conditional comparison even when there is no order. `minimum_slots` is present as a number only for matching lower and upper bounds. A value of `infinite` requires a witness surviving every permitted action. A null price can mean a gap, an unresolved feasibility problem or no suitable upper construction. Check `result.status` and the two prices.

## Return a scalar report

Use `work-read SPEC PLAN REPORTS --port PORT --out READOUT`. Supply all purchased work values keyed by their issued identifiers. Bind `reports.certificate` to `fork.io.sha(plan)`. The optional port is a feasibility witness, checked against the history and new readings. If automatic reconstruction fails, the program leaves the question unresolved. A conservative interval that crosses the limit by itself does not prove both endpoints are attainable.

To rerun the example independently, use `python3 -B -m fork work-spice examples/work/spec.json examples/work/certificate.json examples/work/pass/port.json work/circuits --simulate`. The adapter generates decks from checked numeric fields. It also simulates the original high-current load. Do not use generated decks as commands for a physical apparatus. [Eighty recorded checks](../results/work/execution.json) cover selected simulation cases.

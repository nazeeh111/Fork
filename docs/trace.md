# Qualify a load from a recorded response

An agent proposes a current profile. You have one or more transients from the same port. Fork bounds the new response, produces competing circuits when the evidence permits them, and can price a range extension for a schedule with flexible work. Everything runs locally. No command here connects to an instrument.

For imperfect-current meters or multiple instruments, [price a permitted menu](meters.md). For an oscilloscope CSV, [check the raw channels](waveforms.md).\n\n## Start with the executable job

Python 3.11 or later is enough for the complete worked qualification. Use a new output directory for each run.

```sh
job=examples/accelerator
python3 -B -m fork qualify "$job" --out work/brief
python3 -B -S -m fork qualify-check "$job" work/brief/decision.json
```

The [brief](../examples/accelerator/spec.json) specifies a 12 mV limit on **slot-average** drop. Slots last 100 ns. The [proposed load](../examples/accelerator/load.csv) peaks at 54 mA. The [simulated pilot](../examples/accelerator/pilot.csv) is one 10 mA slot followed by zero current. The original profile fails even under the linear model. The [requirements](../examples/accelerator/requirements.json) allow individual 1 mA units to move up to three slots later. All 9,900 pC must be delivered by slot 10. Slots 11 and 12 are a recovery tail.

Linear-only retiming can meet the voltage limit. A passive excess drop outside the tested band could invalidate that answer. The minimum requested command is **15.1 mA**. It gives at least 15.07 mA at the stated tolerance. The mathematical minimum delivered amplitude is 15 mA. The requested profile is contingent on the new reading.

The folder contains `decision.json`, its plain text summary, the order and a blank return template. The order is limited to the declared equipment envelope. The template is deliberately incomplete. For this example replay one of the two already generated simulation reports.

```sh
python3 -B -m fork qualify "$job" --using work/brief/decision.json \
  --reading "$job/linear.json" --out work/accepted --gate
python3 -B -S -m fork qualify-check "$job" work/accepted/decision.json \
  --reading "$job/linear.json" --gate

python3 -B -m fork qualify "$job" --using work/brief/decision.json \
  --reading "$job/knee.json" --out work/rejected
```

The first receipt writes `verified.csv` with the new schedule. Even a successful check never approves the original 54 mA profile. The second reading exceeds the response of every compatible linear system. Fork constructs a compatible excess drop under which the proposed replacement fails. A four-slot alternative exists. Its status is `requires_delay_change` because the submitted deadline allowed only three. Nothing is sent for execution. Inspect `result.observation.recovery`.

The checker takes the trusted original job and actual reading separately. A checksum authenticates neither file. Store the originals and the independent laboratory authorization outside the generating agent's control. Exit code 0 normally means the command ran and checked its result. With `--gate`, exit code 0 requires a verified revision. Pending, refused, inconsistent and unresolved outcomes return 1 under that gate. A malformed job or proof returns 2.

## Use your own data

Copy the [job structure](../examples/accelerator) locally. Delete the simulated return files in the copy. Three files describe the physics and another describes workload flexibility.

| File | Required content |
|---|---|
| `spec.json` | Source, conditions, slot duration, property, history and explicit test limits. |
| `load.csv` | `slot,current_ma` with consecutive one-based slots. Add idle slots explicitly. |
| `pilot.csv` | `slot,current_ma,drop_mv`. One aligned held-current experiment from reset. A blank voltage is unknown. The current column must be complete. Use one distinct file per experiment. |
| `requirements.json` | Completion slot, maximum deferral, current ceiling, amount of work per grid increment and justified initial linear range. |

Each slot is a **held** incremental current. The measured voltage is its mean incremental drop over exactly that slot at the same physical port. A single sample from the middle of a slot is insufficient unless its relation to the mean is bounded. Reference subtraction, edge shape, trigger delay, timing uncertainty and calibration all enter the measurement budget. Use decimal strings for exact fractional inputs. Plain numeric columns require the units in the headers. Omit units from individual cells.

For a contract in memory, replace `load_ma: "load.csv"` with an array. Replace each `csv` key with matching `current_ma` and `drop_mv` arrays. Missing reported drops become JSON `null`. The CLI reads only simple sibling CSV names in a job. The agent API accepts only expanded data. A changed value, threshold, action permission or charge invalidates a saved proof.

Use `source` equal to `synthetic` for simulations, `archive` for licensed historical observations and `permissioned` for new lab data. Each permissioned capture requires a local `approval` object with `local_permission`, `calibration`, `quality_checked` true and `raw_sha256`. Keep actual private captures, all reports, calibration references, local identifiers and generated receipts out of Git. The checker validates the format of this record. It cannot determine who owns the data or whether a calibration is scientifically adequate.

### Know what the assumptions buy

- The nominal model is a causal, stationary, passive linear incremental one-port at zero initial state. Order and topology are unrestricted. The voltage criterion protects the largest **signed drop**, one selected slot or total input work. It says nothing about an unobserved instantaneous spike.
- The calibration extension additionally admits an odd static voltage drop. It is zero up to `linear_through_ma` and convex nondecreasing above that amplitude on the positive side. The law has no prior upper slope bound. Establish the initial range independently. An observed small step alone cannot establish it.
- Calibration and deployment share the same electrical law. Exact delivered current readback is part of the inverse price theorem. `delivery_ma` is a bound on command tracking error. A noisy readback is a separate uncertainty. In its presence, use `trace` with current boxes or decline the inverse price until its stronger premise is justified.
- Moving work requires independent evidence that the current is divisible in the specified increments, each unit can be delayed as declared and retiming preserves the circuit response. Do not use a load trace as proof of application-level schedulability. Data dependencies, computation quality and functional deadlines outside this contract remain separate.
- Even a single-slot range test needs external hardware protection and independent permission. The unknown branch can rise arbitrarily fast above the starting band. If there is no safe way to limit the test, set `fixture.permitted` false. A price is useful when no test is authorized.

[Proof of the inverse price](../research/calibration.md) · [Laboratory handoff](trace-protocol.md)

## Ask the narrower questions separately

```sh
python3 -B -m fork trace "$job" --out work/baseline
c=work/baseline/certificate.json
python3 -B -S -m fork trace-check "$job" "$c"
python3 -B -m fork retime "$job" "$c" --delay 5 --finish 10 \
  --quantum-ma 1 --out work/timed
python3 -B -S -m fork retime-check "$job" "$c" \
  work/timed/requirements.json work/timed/retime.json
python3 -B -m fork calibrate "$job" "$c" "$job/requirements.json" --out work/price
python3 -B -S -m fork calibrate-attack "$job" "$c" "$job/requirements.json" \
  work/price/qualification.json 15
```

`trace` is the general time-domain solver. `bounds.csv` shows two admissible responses. Each column belongs to one circuit for the entire waveform. Its values are not necessarily pointwise extrema. For a peak claim there is also a separate guaranteed upper envelope. A verified limit requires a feasible port and a bound covering every protected slot. If even the lowest possible peak is above the ceiling, every feasible port fails. A witnessed disagreement returns `ambiguous`. Search failure without proof returns `unresolved`. Contradictory evidence never passes.

Use `retime` without a quantum for a continuously divisible proposal. With a current grid and a compatible decreasing worst-case kernel it also minimizes the peak at the shortest delay. Stress the calculation with `--above-ma 20 --slope-ohm 0.5` if independent evidence justifies this larger band and slope, or `--slope-ohm unbounded` for unrestricted excess outside the declared band. The routine requires all recorded and authorized test amplitudes to lie inside that band for this separate stress argument. Use `calibrate` when the band itself needs extension.

For `calibrate-attack` the two ports share the same linear kernel. Only the second has the two odd voltage ramps. The output gives the slope and starting current of each. Applied at 15 mA, the adversary can clip delivery to 14.97 mA within tolerance. The voltages differ by at most 0.4 mV on every allowed slot. Both can produce the midpoint under ±0.2 mV readout error. By the ninth slot the adverse system cannot deliver the required charge within the voltage limit.

### Irregular evidence, ringing and short probes

Install the numerical search dependencies for arbitrary histories with `python3 -m pip install .` in a project environment. The rational checker remains independent of the optimizer. Without numerical libraries, histories that need the general search receive an explicit unresolved result. An unresolved receipt supplies no authority to release the design. A signed integer search can still try exact interval splits. Fill `history` with observed experiments. Each may have its own length, voltage tolerance and optional `current_error_ma`. A first slot whose current clearly exceeds the error is usually enough to derive a mass cap. Without a usable first coefficient provide a defensible `mass_cap_ohm` or leave the question open.

Use `metric` equal to `peak_mv`, `sample_mv` with a one-based `slot` or `work_pj`. Input lengths are at most 128 slots, with at most 16 historical captures and 256 reported historical voltages. `fixture` separates permission, charge, intensity and precision. `peak_ma`, `quantum_ma`, `signed` and optional `jump_ma` constrain commands. A step-size limit also applies from and back to zero. `delivery_ma` and `error_mv` describe independent absolute tolerances. Each capture costs its length plus `reset_slots`.

For an ambiguous result `trace` may write `request.csv`. Each row binds the request hash, capture index, slot and commanded current. Return calibrated delivered current and drop in a copy. Apply `fork trace-update JOB CERTIFICATE FILLED.csv --reference REF --out NEW`. Include `--approval LOCAL.json` for permissioned records. For current readback uncertainty, use JSON with a per-capture `current_error_ma` and ensure the entire actual interval fits the delivery allowance. Check the update with `fork trace-update-check JOB CERTIFICATE NEW/observation.json NEW/update.json`.

The verifier reserves space for every requested slot before issuing a capture. A `record_limit` result is a pre-purchase refusal. For an aborted capture submit the single object `{"abort":"operator stop"}` in its position in the `captures` array. An all-null voltage vector also records an unusable test. Both consume the posted charge and keep the earlier history. Use the approval fields for real observations, including a stopped trial.

A diagnostic purchase can separate the two **clear** classes, values at least one guard on either side of the threshold, while leaving the threshold unresolved. A missing value cannot be imputed to obtain clearance. An estimate of zero remaining useful purchases is not a release flag. The certificate distinguishes the necessary and sufficient prices. It labels a price exact only with matching bounds. For ringing upper responses a separate integer proof can establish the calibration price on the submitted command grid.

Use `fork trace-spice JOB CERTIFICATE DIRECTORY --simulate` to export and run idealized resonator witnesses. A generated SPICE load may exceed the permitted **test** current because it represents an offline simulation of the proposal. Never copy these drives directly into a lab controller.

[Continuous-frequency derivation](../research/trace.md) · [Calibration theorem](../research/calibration.md) · [Independent replay](reproduce.md)

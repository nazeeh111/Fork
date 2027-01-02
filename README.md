# Fork

**Which measurement would justify the design?**

An engineering agent proposes a load. Fork looks for another physical system that fits the same measurements and breaks the proposed limit. It can export the competing models, find a less demanding schedule, and prove which permitted test would settle a specified decision. When the evidence cannot support a release, Fork keeps it open.

[Research report](paper/Fork.pdf) · [Sharing evidence](paper/Transfer.pdf) · [Bring a waveform](docs/waveforms.md) · [Test a hidden mechanism](docs/carryover.md) · [Engineering API](docs/engineering.md) · [Reproduce](docs/reproduce.md)

## Can one calibration clear 25 readings?

In this simulation a meter drifts while measuring 25 sites. Fork can propose a check of one stored standard, ask for independent retests, or show exactly how a cheaper plan can miss a bad part.

| Unknown jumps allowed in the meter correction | Least cost in the simulation |
|---|---|
| 0 | 1 midpoint standard |
| 1 | 3 device retests |
| 2 | 25 local checks |

All prices assume one credit per observation. The guarantee serves a specified class of good devices and protects against the stated number of breaks. The input is an ordered CSV and a meter contract. Run the example from the repository root with Python 3.11 or later.

```sh
python3 -B -S -m extensions.bridge --demo work/cal
python3 -B -S -m extensions.bridge --csv work/cal/sites.csv --meter work/cal/meter.json \
  --jumps 1 --challenge zero.J13 --out work/cal/counterexample.json
```

The counterexample preserves the midpoint report and breaks the drift bound just before the second site. The first site can then exceed 5 mΩ. [Use a different CSV](extensions/bridge/README.md) · [Why adaptive policies cannot pay less](paper/Calibration.md) · [Lean proof](extensions/bridge/Bridge.lean)

The prices above come from a constructed example. On a different test with 71 archived impedance sweeps, evenly spaced queries tied the planner. In 12 sweeps, the data violated at least one transfer bound learned from development devices. [Results and limitations](paper/Calibration.md#3-where-the-method-failed-to-improve-on-a-simple-control)

## When does one device need its own test?

Two replicas have the same current history. One possible device drops 16.951 mV at slot 11. Another reaches 17.016 mV, above its 17 mV limit. Both explanations fit the earlier observations and the same 35 proposed reports. A separate read on the second replica distinguishes them. The result is conditional on the measurement contract.

![The two models straddle 17 mV. A direct contrast gives either 0 to 6 or 26 to 32 microvolts.](assets/replica.svg)

Check the constructed pair from the repository root. Python 3.11 or later suffices. The default examples run locally on a CPU with the standard library.

```sh
python3 -B -S -m extensions.order_prices.challenge
python3 -B -S -m extensions.order_prices --slack-mohm 50 --spread-mohm 2 --budget 35
```

In this retrospective simulation of 29 workloads, 35 further contrasts suffice under exact sharing within each network. Allow a 2 mΩ difference between replicas and 36 are needed. With no transfer, 87 are needed. These prices assume at most 50 mΩ of additional resistance beyond the ordered component. Each contrast uses three separately reset runs. Earlier purchases are excluded.

**[Try your own jobs](extensions/README.md)** · [Read the eight-page proof and study](paper/Transfer.pdf) · [Check the separate optimizer](extensions/order_prices/README.md)

In a [simulated robot gripper](extensions/controls/README.md), two designs match the same first two readings. After a second grip, their displacements differ by more than 15 µm. Check why one unloaded reading is sufficient and why every cheaper test can fail.

The portable evidence tool combines the core CLI, a single-device tolerance audit and the multi-device planner. Run `python3 -B -S -m extensions.build --out work/fork-evidence.pyz` to build it. The [worked example](extensions/README.md#replay-the-observation-that-changes-the-decision) checks an incomplete transcript, a passing return and a surviving counterexample against the same plan.

## A failure no first pulse can reveal

Both simulated devices below agree with the calibration and two additional readings. The first two pulses look identical. On the third, one device stays at **3 mV** and the other reaches **8.07 mV**, above the 3.5 mV limit. One extra measurement can separate these two explanations.

![Both models fit the prior measurements. At slot three one predicts 3 mV and the other 8.07 mV. Their proposed test contrasts differ by 1.69 mV.](assets/counterexample.svg)

Run this from the repository root with Python 3.11 or later. It works offline on a CPU without installing packages.

```sh
job=examples/carryover
python3 -B -S -m fork carryover-check "$job" "$job/memory-decision.json" \
  --returns "$job/memory.json" --models work/pair
python3 -I -B -S fork/predict.py work/pair/models.json
```

The standalone predictor evaluates both systems with exact fractions. Change the input with `--current-ma 3 3 1 3`. To check the exported models against the original evidence, rerun the first command with `--check-models work/pair`. These two examples are witnesses. Predictions on another load do not certify it against every possible system.

### Which measurement would change the decision?

Reuse the two paid readings. Allow the lab to replay a prefix of the actual workload.

```sh
python3 -B -S -m fork revisit "$job" --fixture "$job/followup.json" \
  --prior "$job/memory-decision.json" --prior-returns "$job/memory.json" \
  --out work/follow
```

Fork selects the first three holds, followed by a 1 mA read. It also gives the two control runs needed to isolate the history effect. Their combined result is called a **contrast**. A sufficiently low contrast certifies the fixed schedule under the stated assumptions. A high one leaves a checkable violation. [Replay both outcomes](docs/carryover.md#a-smaller-question-after-a-hold)

The required evidence depends on how much physics the engineer can justify. [Ordered histories](research/revisit.md) allow a more stressful prefix to cover a milder one. For this synthetic job without earlier contrasts, one measurement suffices under that order. Independent histories need three. With a [different fixture](examples/carryover/fixture.json), Fork can synthesize a pulse and [prove the least charge across all allowed waveforms](research/carryover.md#designing-a-drive-instead).

## Follow one workload through six measurements

```sh
python3 -B -S -m tools.history_case D-2-3 --out work/D-2-3
```

This rebuilds a [history study](results/carryover/README.md) case with a load adapted from an OpenThread current trace and simulated circuit voltages. After four additional measurements, two compatible systems still predict peaks of **16.747 mV and 18.284 mV** on opposite sides of the 17 mV ceiling. Two more observations bring the checked upper bound to **16.756322 mV**. The simulated peak was 16.429486 mV. The case was used during development.

The output preserves each order, return, decision, the two executable models at step four and the final CSV. [Replay selected steps and check the export](docs/carryover.md#inspect-an-archived-workload).

## Redesign a load without losing charge

![A 54 mA burst and a lower-peak revision with the same charge. The revision passes on one simulated system and fails on another.](assets/burst.svg)

An accelerator job draws up to 54 mA. The last calibrated point is 10 mA. All 9,900 pC must arrive by slot ten. Each unit may move at most three slots later. The mean voltage drop in every slot must stay within 12 mV. An unknown nonlinear loss could appear above the calibrated range.

The least sufficient command in this example is **15.1 mA**. A smaller test can leave two passive systems indistinguishable even after repeated adaptive measurements. In one, at most 9,200 pC can arrive by slot nine, when 9,700 pC are due. [The proof](research/calibration.md) specifies the linear band, convex series loss, delivery error, readback and scheduling assumptions.

Run the synthetic job and independently check the order.

```sh
job=examples/accelerator
python3 -B -S -m fork qualify "$job" --out work/burst/order
python3 -B -S -m fork qualify-check "$job" work/burst/order/decision.json
```

The order contains the proof, one proposed measurement and a blank return template. Try the two simulated returns.

```sh
python3 -B -S -m fork qualify "$job" --using work/burst/order/decision.json \
  --reading "$job/linear.json" --out work/burst/pass --gate

python3 -B -S -m fork qualify "$job" --using work/burst/order/decision.json \
  --reading "$job/knee.json" --out work/burst/challenge
```

| Measured mean in simulation | What the returned evidence justifies |
|---|---|
| 7.248 mV | The revised load meets the deadline and has a certified peak mean drop of at most 11.05156 mV. |
| 10.563 mV | The linear explanation fails. A compatible loss defeats the proposed revision. Recovery needs four slots of deferral, beyond the brief. |

The original burst fails. The gate applies only to the **revised schedule**. Check the exact CSV an engineering agent intends to use.

```sh
python3 -B -S -m fork qualify-check "$job" work/burst/pass/decision.json \
  --reading "$job/linear.json" --profile work/burst/pass/verified.csv --gate
```

No command operates hardware. Conditions on current, initial state, time alignment, passivity and the allowed nonlinear response need independent justification. Slot means cannot establish an instantaneous limit.

## Is another test worth buying?

A different instrument menu puts a price on each acquisition. Compare every latency allowance while keeping charge and completion fixed.

```sh
python3 -B -S -m fork tradeoffs examples/accelerator \
  --menu examples/accelerator/meters.json --out work/burst/delays.json
python3 -B -S -m fork tradeoffs-check examples/accelerator \
  --menu examples/accelerator/meters.json work/burst/delays.json
```

| Deferral allowed | Least sufficient test cost |
|---|---|
| 0–2 slots | No permitted combination suffices |
| 3 slots | 2 credits |
| 4–9 slots | 1 credit |

Credits are illustrative. The proof leaves the submitted deadline intact. In a [second example](docs/meters.md), a precise low-range meter and an imprecise high-range meter together cost three credits. Either alone leaves a failure possible. The least sufficient single instrument costs nine.

[Why the lower bound covers adaptive choices](research/menu.md) · [Check a raw CSV](docs/waveforms.md) · [Formal proof scope](proofs/README.md)

## Bring another design

| Input | Start with | Result |
|---|---|---|
| A schedule verified from rest | [`fork carryover`](docs/carryover.md) | A failure under delayed resistance, competing executable models or a sufficient contrast |
| A workload that needs more evidence | [`fork revisit`](research/revisit.md) | A minimum count under a declared history order, or the shortest still possible success |
| A load and an impulse history | [`fork qualify`](docs/trace.md) | Necessary calibration range, deadline failure or charge-preserving revision |
| A list of priced instruments | [`fork qualify --menu`](docs/meters.md) | Next test, minimum worst-case bill and counterexamples for cheaper options |
| Timestamped voltage and current | [`fork scope`](docs/waveforms.md) | Error intervals that account for sampling gaps and clock uncertainty |
| Sparse voltage histories | [`fork trace`](research/trace.md) | Bounds over every frequency and realizable competing circuits |
| Impedance sweep and loss claim | [`fork verify`](docs/engineering.md) | Unknown resonances, omitted structure and measurement cost |
| A work meter and signed excitation | [`fork work`](docs/work.md) | Lower-peak test waveforms and the cost of distinguishing margins |
| Partial step response | [`fork shape`](docs/shape.md) | Endpoint bounds and fault-tolerant sensor choices |

Install with `python3 -m pip install .` in a virtual environment for numerical searches and the `fork` command.

```sh
fork verify examples/rail/design.json --claim examples/rail/claim.json \
  --evidence examples/rail/evidence.json --budget examples/rail/budget.json \
  --out work/rail.json
fork-check work/rail.json
fork request work/rail.json
```

Connect a design agent with [Python or JSON lines](docs/engineering.md). The [thermal adapter](integrations/thermal.py) shows how to introduce a different apparatus. Keep real captures private and bind them to local authorization and calibration.

## What survived testing?

[The history study](results/carryover/README.md) reopened 61 previously qualified loads in simulation. Adding delayed resistance made 27 exceed the limit. Initial tests verified six and withheld 55, including 28 that would actually pass. Repeating selected workload histories recovered 23 of those 28. Both strategies below reached the same decisions with optional follow-up enabled. Five passing schedules stayed unresolved. Neither released a simulated violation.

| Follow-up assumption on the 55 withheld schedules | Additional contrasts | Separate reset runs |
|---|---:|---:|
| A more stressful history can bound a milder history | 112 | 336 |
| Each distinct history needs its own evidence | 342 | 1,026 |

Both policies had the same allowed measurements and budget. The first assumes more physical structure. This was a retrospective comparison after inspecting the cases. The counts exclude the initial 58 contrasts. No new hardware was tested.

- **Six simulated power networks.** Fork guaranteed 61 of 96 jobs for 180 illustrative credits. The best informed single-test rule tied it. An independent integer optimizer agreed on all 1,440 prices or refusals across the delay study. Of 35 unguaranteed jobs at the submitted delay, 29 already fail on an admissible linear core. Six need more guaranteed range. [Full comparison and limitations](results/reset/README.md)
- **A missed mechanism.** A series law invisible throughout the permitted test range overturned all 16 original linear passes in a constructed stress test. Maximum-current testing sometimes cleared more jobs than the minimum-range policy when readings were favorable. [First study](results/current/README.md) · [Ringing extension](results/ringing/README.md)
- **A control that erased an apparent advantage.** A 16-fold difference in estimation precision disappeared after matching exposure and using fixed meter error. [Comparison](research/work.md)
- **Published battery data.** A transferred rule decided 507 of 538 observed Samsung endpoints correctly and abstained on 31. A fixed reading on the sodium archive was cheaper at the same decision count. An earlier impedance policy missed all three violations on a separate derived task. [Samsung](results/arts/README.md) · [Sodium](results/sodium/README.md) · [Impedance](results/bit/findings.md)

These findings cover mathematical bounds, simulation and retrospective measurements. No new physical validation, independent adoption or general speedup has been established. The [outside-lab protocol](docs/trace-protocol.md) defines the first adoption test. An independent group uses a recommended measurement to improve a real prediction on a withheld outcome.

## Recheck the project

```sh
python3 -B -S -m tools.demo
python3 -B -S -m tools.verify_release --examples
python3 -B -m unittest discover -s tests -t . -v
```

[Reproduction and offline packaging](docs/reproduce.md) · [Review findings](EXPERIMENT_AUDIT.md) · [Evidence contract](docs/evidence.md) · [Decision rules](docs/acceptance.md) · [Contributing](CONTRIBUTING.md)

Fork code is [MIT licensed](LICENSE). Derived data retain their [source licenses](docs/reproduce.md#sources-and-rights). Original recordings and build products stay out of the public checkout.

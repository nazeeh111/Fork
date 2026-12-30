# Fork

**Which measurement would justify the design?**

Fork checks proposed electrical designs against the evidence an engineer already has. It searches for two physical systems that fit the readings but disagree on the claim. When the evidence falls short, it can price a measurement, reschedule a load without discarding charge, or show why even a perfect meter would leave a failure possible.

The first application is power delivery. The verifier runs locally on a CPU. A second person can replay the saved reasoning with standard Python, the original design and the actual returns.

[Research report](paper/Fork.pdf) · [Bring a waveform](docs/waveforms.md) · [Choose instruments](docs/meters.md) · [Engineering API](docs/engineering.md) · [Reproduce](docs/reproduce.md)

![A 54 mA burst and a lower-peak revision with the same charge. The revision passes on one simulated system and fails on another.](assets/burst.svg)

## One design, two possible outcomes

An accelerator job draws up to 54 mA. The last calibrated point is 10 mA. All 9,900 pC must arrive by slot ten. Each unit may move at most three slots later. The mean voltage drop in every slot must stay within 12 mV. An unknown nonlinear loss could appear above the calibrated range.

The least sufficient command in this example is **15.1 mA**. A smaller test can leave two passive systems indistinguishable even after repeated adaptive measurements. In one, at most 9,200 pC can arrive by slot nine, when 9,700 pC are due. [The proof](research/calibration.md) specifies the linear band, convex series loss, delivery error, readback and scheduling assumptions.

Run the synthetic job from the repository root with Python 3.11 or later. These commands need no install.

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

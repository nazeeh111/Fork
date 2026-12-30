# A shared menu of instruments on six power networks

**The cheapest sufficient single test tied the portfolio planner on all 96 decisions.** In this challenge the value of the planner is the evidence showing why a purchase is sufficient or futile. The [two-test construction](../../examples/dual-range) proves that complementary instruments can matter in principle.

A [local plan](../../research/reset-transfer-plan.json) fixed the five [instruments](../../research/meters.json) before this supplementary computation. We used the same sixteen transformed workload proposals as in the [earlier comparison](../current/README.md). Each trial starts from reset. The new allowance is two trials of three slots each and ten cost credits. The known band is 10 mA. Voltage, delivered current and reported current have separate error allowances. All costs are illustrative. The 17 mV claim concerns the largest signed slot mean over sixteen slots.

## Guaranteed coverage at the same limits

| Choice | Jobs guaranteed out of 96 | Tests | Credits |
|---|---:|---:|---:|
| No extension | 0 | 0 | 0 |
| Fork | 61 | 61 | 180 |
| Least costly sufficient single, with feasibility table | 61 | 61 | 180 |
| Lowest-cost 35 mA range | 60 | 96 | 288 |
| Most precise 35 mA range | 61 | 96 | 960 |
| Bayesian D-optimal portfolio | 40 | 192 | 672 |
| Uniform over affordable nonempty sets, expectation | 441/11 | 1,632/11 | 5,568/11 |

Each row uses the same impulse, offers and scheduling objective. One count means every compatible **linear** reference would receive a valid schedule despite the possibility of additional convex loss in competing systems. The uniform rule averages the eleven nonempty sets exactly. D-optimality maximizes the determinant of prior precision plus the information from three local hinge coefficients. The prior and error conversion are in the plan. That criterion favors a different measurement than the deployment guarantee. It selected `short + trimmed`. The comparison gives the single-test rule access to the independently computed feasibility table. Every control was scored on that table. Search and simulation times are unequal. No economic or population effect is inferred.

[Case C-3-3](proofs/C-3-3.json) needed the reference instrument. The least expensive full range could not guarantee that job. A full-range purchase on the 35 unguaranteed jobs might still produce a favorable reading. The [earlier study](../current/README.md#shared-readout-and-scheduling-controls) shows this effect. No claim is made that throwing away that opportunity is optimal under a probabilistic objective.

## Different designs

The earlier four synthetic rails were exposed during development. E adds a two-node RC ladder. F couples two loaded nodes through a lossy inductive link. The [circuit descriptions](../../bench/reset_ports.py) and the [planner inputs](../../bench/reset_study.py) are separate. The [two pilot traces](pilots.json) precede the [96 saved decisions](orders.json). The authors generated the decisions before evaluating the 32 [additional original load simulations](designs.json). That chronology is a local report. New reproductions require the full registered order digest at the start and check it again at the end. They also keep a starting marker next to the raw simulated outputs. There was no independent custodian or blind device test.

Of the new original profiles, 15 were verified in the linear family, 16 falsified and one ambiguous. All 32 numerical peaks were in the calculated intervals. No decided case was wrong in these simulations. The two additional circuit families yielded 14 and one qualifying orders respectively. Across [two new pilots](pilots.json) and [32 designs](designs.json), the largest discrepancy between ngspice and a separate state transition calculation was below 0.0000081 mV. The independent state calculation uses 60-digit decimal arithmetic and is also compared with a matrix exponential.

For the selected policy only, the [return table](summary.json) replays both a linear system and a different system with 0.65 ohm excess slope beyond 10 mA at nominal delivery. Analytic mean reports are rounded to nine decimal places. All 61 linear references cleared. On the changed systems, 59 contingent schedules failed the simulated limit, two qualified and no false release was observed. A conditional release cannot establish that the assumptions hold in hardware.

## What prevented a guarantee?

A separate [post hoc sensitivity analysis](../../research/latency-plan.json) covers all fifteen deferral allowances for each of the 96 jobs. It preserves total charge and the completion slot. At three slots of deferral, 29 of 35 failures already have a compatible **linear** core on which every legal schedule fails. For the remaining six, even perfect measurement at the greatest guaranteed current leaves an unobserved increase possible. Better resolution by itself would not repair these 35 guarantees.

Relaxing deferral through the completion deadline made five existing guarantees cheaper and added one. All six changes concern the same workload (`2-1`), repeated on the six circuits. The [complete curves](latency.json) require 321 endpoint proofs for 1,440 prices, including infeasible points. Adjacent equal optima certify every intermediate delay. The [separate integer comparison](latency-oracle.json) examines every combination and the two diagnostic relaxations at both endpoint settings. Those solver statuses are a control. The exact certificates in [latency](latency) supply the proof.

## Reproduce locally

```sh
python3 -B -S -m bench.reset_score
python3 -B -S -m bench.delay_compare
python3 -B -m bench.reset_oracle --record work/independent.json
python3 -B -m bench.delay_compare --solve work/independent-delays.json
python3 -B -S -m bench.reset_ports pilots --record work/pilots.json
python3 -B -S -m bench.reset_ports designs --orders results/reset/orders.json --record work/designs.json
python3 -B -S -m bench.current_score --record work/fresh.json
python3 -B -S -m bench.scope_replay work/fresh.json --out work/imported.json
```

The first two commands independently check the price certificates and compare to saved control records without numerical libraries. The next two require SciPy. The [independent reference](../../bench/reset_oracle.py) computes every integral voltage cap by checking all chords and uses actual slot increments in 1,152 mixed-integer solves. Feasible schedules are rechecked exactly. The next three commands need ngspice. Use new output paths.

The final command tests the [timestamped importer](../../docs/waveforms.md) on 62 earlier numerical reset readings covering 48 distinct waveform digests. It uses the recorded simulated voltage and a constructed command channel, excluding the first and last nanosecond of the ideal hold. It assumes a slew bound of 0.00002 mV/ns and the error model in [imported.json](imported.json). The widest mean interval was below 0.010661 mV. The replay enforces the same width limit and checks every reduction digest for unchanged waveform bytes. Both the numerical mean and independent predicted mean were inside each interval. This comparison cannot validate an actual current sensor or its timing.

The proposals are adapted from four OpenThread PPK2 records by xaver-zak. [Source, changes and CC BY-SA 4.0 terms](../../data/current/README.md) apply to the derived workload data and results. The code is MIT. All outcome voltages here are simulated. Workloads overlap in source, circuits repeat, and the observations have no claim to statistical independence.

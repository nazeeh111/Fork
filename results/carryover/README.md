# The cost of checking a burst twice

[Run a small case](../../docs/carryover.md) · [Physical witness and interval proof](../../research/carryover.md) · [When a follow-up is possible](../../research/revisit.md) · [Typed evidence](../../research/carryover-evidence.json)

**Study status.** This is retrospective software testing on simulated responses. The current schedules are adapted from earlier workloads. Six electrical networks and 16 related loads recur. No new hardware data, independent custodian, matched CPU allocation or population inference. The wider follow-up grant changes the experiment. The more efficient comparison also depends on a stronger physical assumption.

## What the earlier pass allowed

We used the [earlier 96 decisions](../reset/README.md) and their simulated linear returns. Every prior qualification is checked before use. The 35 jobs without a release receive no new schedule. Among 61 releases, the earlier worst cold response remained feasible in 50. In 11, a new upper first coefficient was verified against the old pilot before pricing the challenge. Keep the exact approved current profile throughout.

Each observation is a **contrast** of three reset trajectories. Compare the drop at the end of a conditioning prefix and a final read with the corresponding prefix-only and read-only trials. Only this difference enters inference. Each trajectory is a separate simulated run. A contrast costs the listed price even when the response does not help.

## Stage 1. Challenge the cold model

[Plan](../../research/carryover-transfer.json) · [Fixture](../../research/carryover-probes.json) · [Orders](orders.json) · [Separate interval control](controls.json) · [Both branches](score.json)

| Assumption used to choose tests | Priced jobs | Total credits | Sufficient over all mixtures |
|---|---:|---:|---:|
| Fixed retention 0.5 | 58 | 495 | 47 |
| One unknown retention | 58 | 532 | 58 |
| Best sufficient single test | 58 | 532 | 58 |
| Unknown positive mixture | 58 | 532 | 58 |

All rows have the same per-job ceiling of ten credits, with up to two of the same five offered contrasts. The goal is to qualify the fixed revision for every compatible zero-additional-loss reference and every allowed error, while guarding against any compatible monotone function of a mixture. The fixed-retention policy would leave 11 purchased guarantees exposed. The single-test rule tied the full planner. The [two-mode trap](../../examples/carryover) is a constructed possibility. It did not affect the optimum on these workloads.

A separate calculation checked all 976 subsets including empty choices across 61 jobs. It agreed on every full-model price or refusal. [The control](../../bench/carryover_controls.py) uses Bernstein coefficients over subintervals and direct state recursions. For two histories it intersects intervals of blending weights with a common weight across all retentions when checking a target. The single-mode version allows the protecting history to change with retention.

For the simulated follow-through we used the same [cold circuit calculation](../../bench/reset_ports.py) and two numerical laws. The delayed law adds a resistance clipped between 0 and 0.25 Ω. Before clipping it equals (S − 2200) / 10000. S is the average of two states with retentions 0.1 and 0.9. At each update add the square of the mA value minus 100, clipped below at zero. The states start at zero. Drive each sampled arm explicitly, round the final contrast to nine places and use the declared error box. The truth calculation uses the known electrical model and a time recursion, independently of which qualifying witness the software chose. No random noise is added.

| Simulated law | Profiles over 17 mV | Verified | Verified over limit | Passing profiles withheld |
|---|---:|---:|---:|---:|
| Cold | 0 | 58 | 0 | 3 |
| Delayed | 27 | 6 | 0 | 28 |

Each row costs 58 contrasts, 174 trajectories and 532 illustrative credits. Three cases lack a sufficient listed test. The original cold guarantee is conditional on its assumptions. It would be incorrect to report 27 verification defects without noting that the new law violates one of those assumptions. Equally, a returned counterexample proves only that some explanation can fail.

## A different fixture. Design the conditioning waveform

[Analysis plan](../../research/conditioning-plan.json) · [Allowed grid](../../research/conditioning-fixture.json) · [Certificates and controls](charge.json)

Allow any nonnegative 1 mA grid prefix through 35 mA and 15 slots. Every arm begins from rest. Read at 10 mA with 0.003 mV contrast error. The cost includes all incremental charge on all three arms. The separate authorization is for a simulation.

On 58 priced cases the synthesized prefixes require **7,109,600,000 pC** in total. The least sufficient constant-level pulse with individually optimized length and amplitude needs **7,266,800,000 pC**. There are 47 strict improvements and 11 ties. In three cases even the maximum drive fails. The aggregate reduction is about 2.16%. The [second implementation](../../bench/conditioning.py) recomputes the packed optimum, checks each uniform length, and propagates the adverse state and resistance directly. These are conditional charge prices, not measurements of battery life or test expense.

## Stage 2. Resolve earlier refusals by matching workload histories

[Assessment plan](../../research/revisit-plan.json) · [Additional grant](../../research/revisit-fixture.json) · [Guaranteed-service policy](revisit.json) · [Optional extension](opportunity.json) · [Post hoc plan](../../research/opportunity-plan.json)

After seeing the delayed outcomes, we asked what information an additional experiment could recover. The 55 withheld profiles include 27 simulated violations and 28 good schedules. Rerun both strategies with the same right to buy at most 15 additional contrasts per job. Each uses a prefix of the submitted revision and reads at 10 mA with 0.003 mV tolerance. Reuse earlier measurements explicitly. No new information is charged to the earlier budget.

The reference class may consume half of each slot's remaining voltage headroom in extra resistance. Every release must still fit the full ceiling. Independent histories allow any repeatable nonnegative function of an above-band prefix, with proportional response at the read. Ordered histories also assume that higher stress at **every** allowed decay cannot reduce resistance. Both families permit departures from the first stage's scalar mixture.

| Strategy on the same 55 earlier refusals | Additional contrasts | Separate trajectories | Newly verified | Passing profiles withheld | False releases |
|---|---:|---:|---:|---:|---:|
| Ordered, service plan | 80 | 240 | 20 | 8 | 0 |
| Independent, service plan | 315 | 945 | 22 | 6 | 0 |
| Ordered, optional continuation enabled | 112 | 336 | 23 | 5 | 0 |
| Independent, optional continuation enabled | 342 | 1,026 | 23 | 5 | 0 |

The first two strategies could guarantee service in 49 of the 55 cases each. A service plan stops early when its actual purchases are fewer than its finite guaranteed count. There were 17 such stops under ordered histories and 27 under independent histories. In the full ordered cohort six profiles were already verified with zero new measurements, 49 had positive prices and six could not be guaranteed. Under independent histories all 55 finite guarantees required new tests. [Counting correction](../../research/review-history.md)

A good outcome can require more tests than a policy needs to meet its reference obligation. Seeing two such misses, D-2-3 and D-4-3, motivated the optional continuation. This calculation prices **the shortest possible successful continuation**, then rechecks the actual response. It spends only with an explicit grant and never counts a hypothetical as observed. The extra 32 ordered contrasts gained three passes. The extra 27 independent contrasts gained one. The last two rows end with identical verdicts on every job, including 31 remaining counterexamples and one case without a possible route using the unused tests. The counts include all early stops. The difference cannot be attributed solely to algorithm efficiency since the ordering assumption carries information.

To charge the entire two-stage policy, add the first 58 contrasts and 532 credits once. Ordered continuation then used 170 contrasts or 510 trajectories. Independent continuation used 400 contrasts or 1,200 trajectories. Both retained the six earlier passes and justified 23 further schedules. Applying the second stage afresh to **all** 61 schedules, including the six passes, uses 112 ordered or 426 independent contrasts in addition to stage 1. Both approaches verified the same 29. These are different accounting populations.

## Recheck

From the repository root, Python 3.11 or later suffices.

```sh
python3 -B -S -m tools.carryover_cases
python3 -B -S -m bench.history_reference
python3 -B -S -m bench.carryover_orders
python3 -B -S -m bench.carryover_compare
python3 -B -S -m bench.carryover_score
python3 -B -S -m bench.conditioning
python3 -B -S -m bench.revisit
python3 -B -S -m bench.opportunity
```

The [history control](../../bench/history_reference.py) imports no Fork code. It takes the cold bound as a premise, rebuilds the order by interval tests, enumerates covers, checks the numerical contrasts against rational dynamics and reconstructs release eligibility. It is a separate computation by the same project. It does not validate the physical assumptions or constitute external replication.

For a fresh generation of the six result files see [the reproduction guide](../../docs/reproduce.md). Each record is bound to the exact inputs or to its source order. The underlying [OpenThread observations and adaptations](../../data/current/README.md) are CC BY-SA 4.0. The associated tabulations, histories and workload-dependent figure retain these terms. Fork code is MIT.

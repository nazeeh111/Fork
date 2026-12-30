# Does an extra voltage reading settle a later threshold?

The [restoration command](../../docs/reproduce.md#restore-the-archived-studies) reconstructs the original per-record files named below in this directory. The public checkout includes the study digests and summaries.

**The original guarded policy failed its decision objective.** It found 79 correct answers among 137 cold starts and 112 observed endpoints. It made no incorrect decision on an observed endpoint, but left 13 of 55 low voltages undetected. A simple trained policy found 82 correct answers and missed three at lower cost. All results here are retrospective.

## Registers and test definition

[Phillip Kollmeyer's public Panasonic data](../../data/pulse/README.md) supply terminal voltages under recorded load pulses. The target is the actual indexed voltage, unlike the computed power proxy in the [impedance study](../bit/findings.md). One cell was tested at five temperatures in sequence. There are 126 warm pulses in the 25 and 10 °C files. They supplied development examples for a 12-neighbor action selector. The assessment set comprises 137 pulses at 0, −10 and −20 °C. Temperature, time, current, past discharge and degradation are confounded. These are not replicates on 137 independent batteries.

The [plan](../../research/pulse-plan.json) fixes the voltage floor of 3.2 V, the 100 mV guard, the 5 mV primary residual and a 25 mV sensitivity. The residual applies to a drop after reference subtraction. It covers sensor, time, step and model errors by assumption. Neither radius came from a calibration. The nominal 8 s endpoint fell between 7.989003 and 8.014994 s after the first loaded row. The 25 early stops remain censored, including nine before the pilot. They are never converted into low-voltage labels. Sixteen of those 25 had a provisional failure decision whose target could not be checked.

A nominal 0.5 s pilot is free to all methods. One query is allowed after it. Cost is elapsed half-seconds beyond the pilot, so a 6 s query costs 11. Missing attempts would be charged in full. All methods stop on the same settled pilot. At 5 mV, 58 pilots were already classified as failing. Only 42 of those had observable endpoints. No physical test count, energy or currency is inferred from the timing model.

Training (`training.json`), assignments (`assignments.json`) and forecasts (`predictions.json`) are linked by [hashes](locks.json). Planning uses a scalar pilot only. The learned policy sees the starting current, reference and pilot drop, with no duration or target. The score table reuses one checked projection for each action. An evaluator holding all potential readings can still inspect them. These records document stage dependencies, without external custody.

## Frozen comparison at 5 mV

| Rule | Correct | Missed violations | Attempts | Wait units | Wait / correct |
|---|---:|---:|---:|---:|---:|
| Pilot only | 42 | 13 | 0 | 0 | 0 |
| 1 s | 68 | 8 | 70 | 70 | 1.03 |
| 2 s | 88 | 6 | 70 | 210 | 2.39 |
| 4 s | 98 | 3 | 70 | 490 | 5.00 |
| 6 s | 107 | 1 | 70 | 770 | 7.20 |
| Uniform action | 90.25 | 4.50 | 70 | 385 | 4.27 |
| Permuted Fork actions | 82.14 | 5.57 | 47 | 433 | 5.27 |
| Trained action | 82 | 3 | 70 | 234 | 2.85 |
| Fork, guarded | 79 | 13 | 47 | 433 | 5.48 |

Uniform is an exact expectation over four actions. The permutation control averages over reallocations of Fork's purchases and skips within temperature, among the initially unsettled cases. It preserves the marginal budget exactly but is an offline control. All rules had zero erroneous decisions among observed endpoints. A missed violation includes an abstention.

| Cold file | Starts | Observed | Below floor | Correct, Fork | Missed, Fork | Wait |
|---|---:|---:|---:|---:|---:|---:|
| 0 °C | 54 | 49 | 23 | 37 | 6 | 204 |
| −10 °C | 47 | 37 | 17 | 25 | 4 | 143 |
| −20 °C | 36 | 26 | 15 | 17 | 3 | 86 |

The 5 mV policy buys four samples at 2 s, thirteen at 4 s and thirty at 6 s. Each observed endpoint lies inside its enclosure. The mean width across all 112 is 5559.97 mV. This extreme width arises partly from unconstrained linear drift after a large pilot drop. The model can imply negative voltages long after a hypothetical unit would shut down. Coverage alone is a poor measure of utility. On the 47 purchased cases, mean absolute midpoint error changed from 2495.47 to 16.83 mV. Holding the pilot voltage constant gives 62.53 mV. A one-mode fit to the same paid readings gives **10.03 mV**, better than the midpoint. The large drop from a weak prior midpoint is unsuitable evidence of comparative prediction gains.

At 25 mV, Fork made 49 correct decisions, missed 16 violations and spent 255. The trained policy made 81 correct decisions and missed six for 506. The complete score (`score.json`) includes both radii, raw rows, missingness, intervals, signed threshold sensitivity and all action weights.

## What failed and what changed

On all 13 observed misses at 5 mV the pilot had already excluded a clear pass. The objective had become vacuous. Ruling out a 100 mV pass margin did not establish a violation. Fork stopped even though a further measurement could help decide the actual threshold. The [one-sided revision](../../fork/obligations.py) changes the question to distinguishing *any pass* from a clear failure, plus the converse condition for a clear pass. It translates each into a shifted threshold with half the guard. Only an unshifted endpoint proof can release the original claim.

We reused the same frozen measurements after seeing the errors. Detection alone produced 64 correct decisions, three misses and 256 wait units. A policy that tries both directions, then detection, then a clear pass, then the latest reading produced 105 correct, three misses and 718 wait units. The latest reading still won on correct count. A same-cost permutation of the revised purchases averaged 105.27 correct. The [reanalysis](../reprice/summary.json) is exploratory. The [separate Leaf study](../leaf/findings.md) checks transfer to another cell.

The 55 hardest two-sided pilot questions were also studied under different clock permissions. All 55 of their observed endpoints passed the floor. That selection makes them suitable for a timing proof exercise but incapable of demonstrating detection sensitivity. See [telemetry results](../../research/stream.md).

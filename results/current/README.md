# External load shapes on four simulated power paths

[Protocol](../../research/calibration-plan.json) · [Input provenance and CC BY-SA terms](../../data/current/README.md) · [Pilot simulations](pilots.json) · [Frozen decisions](issued.json) · [Scores](score.json)

The question is whether a flexible load can be completed by slot 15 with at most three slots of delay, subject to 17 mV maximum slot-mean drop. Every job has an initial 10 mA impulse history and a 1 mA work grid. A fresh probe, when necessary, can use up to 35 mA in tenths of a milliampere. Delivery can differ by ±0.05 mA and the delivered level is read back exactly. The voltage radius is 0.2 mV. The initial linear range ends at 10 mA. The qualification must allow every compatible linear-only core to complete the job, and cannot release an unsafe schedule under the admitted convex excess law.

The 16 loads are transformed from four licensed PPK2 exports spanning three microcontroller families. Repeated windows, devices and circuit pairings are related. No statistical sampling or population inference is intended. The counts below are exact for these inputs. All voltage measurements are simulated. The source hardware was never connected to Fork.

## First evaluation

The policy saw the same pilot for every load on a given synthetic rail. Three rails have decaying impulse ceilings. The fourth rings. On the original 64 linear port and workload combinations the envelope contained every simulated peak. There were 16 passing and 48 failing designs and no incorrect binary verdicts. That says little about behavior beyond the assumed class. A series law silent through 35.05 mA and rising with 2 ohms additional slope above that point changes **all 16 original passes to failures**. This is an analytic stress test of a model assumption.

Among the 48 cases on the first three rails, 31 need a calibration within range. Three would need more current. Fourteen have no finite qualifying command for this brief. The original procedure could not establish a price on any of the 16 ringing cases. [The later extension](../ringing/README.md) keeps that failure visible.

| Rule | Issued tests | Charges | Can guarantee the specified qualification | Authorized range exceeded by proposal |
|---|---:|---:|---:|---:|
| No range extension | 0 | 0 | 0 | 0 |
| Replay at full workload peak | 0 | 0 | 0 | 48 |
| Minimum range from charge deadlines alone | 42 | 126 | 28 | 6 |
| Maximum authorized range | 48 | 144 | 31 | 0 |
| Fork | 31 | 93 | 31 | 0 |

Each rule has the same pilot, one optional acquisition and maximum current. The [comparison](controls.json) counts **availability of a guarantee** at a selected command, including delivery uncertainty. The rules are scored using the exact price certificate. It is not a separate physical run of each baseline. The maximum rule can qualify the same jobs. The difference in requests comes from refusing to buy tests in cases with no guarantee at the authorized range. Those tests might still benefit an engineer with a different objective. Full replay is always prohibited in this setting. A [separate integer program](oracle.json) searches the grid in per-slot coordinates and returns the same price or lack of a legal solution in all 48 cases. Solver infeasibility is only a cross-check. The stored proofs establish necessity. Computation is different across methods.

## Challenge after freezing the purchases

There are 188 downstream ngspice simulations. The initial designs account for 64. The 31 purchased cases contribute a reset trial and a withheld revised load under each of two laws. Four independent pilot simulations precede this table. Slot averages from ngspice and analytic step integrals agreed within 0.000013 mV on the 188 comparisons. That is numerical consistency. The [execution records](simulations.json) include hashes of generated netlists and simulator outputs.

All 31 linear-case readings supported the proposed schedules. A hidden series term rising at 0.65 ohm above 10 mA contradicted the linear explanation on every one of the 31. On these modified systems 29 of the proposed schedules failed the withheld limit. None of those 29 received clearance. One of the two acceptable schedules received clearance directly. The other was conservatively refused. For the 30 rejected proposals the follow-up found one different schedule within the original allowance, one requiring a changed delay and 28 for which the calibrated envelope blocked a guarantee before completion. These are separate interventions on the same jobs.

Nothing establishes how often a deployed rail satisfies these conditions. The objective concerns divisible work and slot means. Real processor dependencies and instantaneous droops require further evidence.

## Reproduce

```sh
python3 -B -S -m bench.current_study
python3 -B -S -m bench.current_compare
python3 -B -S -m bench.current_score
python3 -B -m bench.current_compare --oracle
python3 -B -S -m bench.current_score --record work/fresh-transients.json
```

The first three commands recheck the published results without the upstream CSVs. The fourth needs SciPy. The last generates fresh simulations with ngspice and uses the new readings to reconstruct the decision table. Use a new destination for each attempt. All 188 simulations execute anew. The program retains the numerical waveforms in a local `-waves` directory beside the receipt, checks the digests and re-integrates every slot. Interrupted attempts are never accepted as fresh results. See [the license and optional raw-data reconstruction](../../data/current/README.md). Local digests record the stages and cannot establish independent custody.


## Shared readout and scheduling controls

An [audit follow-up](../../research/shared-control-plan.json) replays the five rules on identical analytic worlds at both nominal delivery and 0.05 mA shortfall, crossing voltage error signs −0.2, 0 and +0.2 mV. The enlarged law is either absent or rises at 0.65 ohm beyond 10 mA. The same calibration response and a common direct enumeration of every integral increment are used for every method at the same test level. If two policies select different amplitudes, each sees its own voltage with the same additive error. These are constructed stress conditions on the original 48 jobs.

The higher-cost rule can sometimes exploit a favorable return on a job without an advance guarantee. The six linear conditions produced the following actual clearances out of 48. A shortfall is subtracted from the command. Under the added 0.65 ohm loss each of the three rules cleared two in every condition.

| Shortfall (mA) | Voltage error (mV) | Fork | Capacity | Maximum |
|---:|---:|---:|---:|---:|
| 0 | −0.2 | 31 | 30 | 34 |
| 0 | 0 | 31 | 30 | 33 |
| 0 | +0.2 | 31 | 28 | 33 |
| 0.05 | −0.2 | 31 | 30 | 32 |
| 0.05 | 0 | 31 | 30 | 31 |
| 0.05 | +0.2 | 31 | 28 | 31 |

At the lower delivered current and upper meter error, the common scheduler yields 31 conditional clearances for Fork, 28 for capacity alone and 31 for the maximum-current rule on the linear cores. Under the added excess law, the same three methods each support two schedules. No certified schedule in the challenge exceeded the simulated limit. On just the 31 minimum requests we **also fix the returned reading** across three schedule choices. With the added law in this adverse condition, checking the original contingent schedule clears one. Recomputing the schedule clears two. Forcing the linear-only earliest schedule through despite the new reading would violate the limit on all 31 jobs. This last rule deliberately ignores contrary evidence. It is an ablation, separate from a well-specified agent comparator.

The [full ledger](shared.json) includes every condition, all planned costs and one digest of the 48-job decision mapping for each condition. Sums of requested amplitudes on jobs with no guaranteed solution are 595.0 mA for maximum range and 334.1 mA for capacity alone. These are sums across jobs, not simultaneous currents or energy. Among attainable jobs the former spends an additional 186.9 mA in summed peak range. The original integer cross-check took 344 solves on A–C and the later one took 144 on D. Each policy had the same simulated instrument access. Search and simulation effort were not matched. Use `python3 -B -S -m bench.common_outcomes --timing work/local-common.json` for local readings and scheduler CPU time. The code does not infer a runtime ranking from these timings.

The workload challenge covers new external current shapes and a distinct circuit family. It was assembled after the methods had been developed on synthetic examples. No new, independently sequestered physical device was used. The study cannot validate generalization to unseen hardware.

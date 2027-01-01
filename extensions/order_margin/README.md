# How wrong can the load model be?

Fork 0.4.0 can use a reading after a more stressful load to bound a milder one. That can save experiments. This companion computes the exact amount of extra history-dependent resistance that a verified schedule can tolerate. If that allowance is too small, it constructs an executable failure and identifies the histories that must be measured directly.

**One case needed a single repeat.** D-2-3 had six matched readings and a 17 mV ceiling. Allow an additional 11 milliohms (mΩ) from a mechanism omitted by the original model. Two devices still fit every prior reading. At slot 9 their drops are approximately 16.654 and 17.028 mV. Only a repeat of the first eight holds followed by the specified read can guarantee the decision under this measurement contract.

## Run the audit

Python 3.11 or later suffices. Run from the folder containing the portable program. No network, optimizer, installation or hardware access is needed.

```sh
python3 -I -B -S fork-evidence.pyz margin demo
python3 -I -B -S fork-evidence.pyz margin demo D-2-3 --slack-mohm 11 --out d11.json
python3 -I -B -S fork-evidence.pyz margin demo D-2-3 --slack-mohm 11 --check d11.json
python3 -I -B -S fork-evidence.pyz margin demo D-2-3 --slack-mohm 10 --gate
```

At 10 mΩ the worst possible slot mean is at most 16.993868 mV. At 11 mΩ the slot 9 contrast must be at most about 1.245055 mV to supply a sufficient direct bound. The display rounds that cutoff down. A separate archived simulation returned 0.2008321 mV. After including that reading, the certified peak is at most 16.756322 mV.

In the portable demo the proposed measurement is printed before the program opens the separate comparison record. The saved receipt uses only the original evidence. The gate, JSON and check modes skip the comparison file entirely. `--gate` always tests the original evidence. Exit 0 means the requested allowance is covered, 1 means the decision reopened and 2 indicates invalid input. Without `--gate` a successfully computed counterexample also exits 0. Use `--json` for the full machine record. A changed file cannot replace an existing saved receipt. Use `unlimited` for `--slack-mohm` to remove the upper bound on the extra resistance.

## Check your own verified job

Use the case layout produced by `tools.history_case`. Point the second argument to a verified ordered step containing the decision, the exact profile CSV and any cumulative matched readings. The checker replays the cold qualification, earlier contrasts and history decision. Keep original instrument records and permissions private.

```sh
python3 -B -S -m tools.history_case D-2-3 --out work/profile
python3 -B -S -m extensions.order_margin work/profile work/profile/step-06 --slack-mohm 11 --out work/margin.json
python3 -B -S -m extensions.order_margin work/profile work/profile/step-06 --slack-mohm 11 --check work/margin.json
```

Run source commands from a checkout containing the extensions. With the portable program, replace `python3 -B -S -m extensions.order_margin` by `python3 -I -B -S fork-evidence.pyz margin`. The program rejects changes to the profile, source contract, evidence and questions bound by the receipt. Independently pin the original inputs. File digests cannot establish who supplied a measurement.

```python
from fork.io import read
from extensions.order_margin.audit import load_case, check
from extensions.order_margin.witness import predict

job = load_case("work/profile", "work/profile/step-06")
receipt = read("work/margin.json")
state = check(job, "11", receipt)
if state != "needs_evidence":
    raise ValueError("This example needs a checked alternative")
current, ordered, alternative = predict(receipt["models"])
print(float(max(ordered)), float(max(alternative)))
```

`retained` means the existing guarantee survives. `needs_evidence` identifies sufficient unused matches inside the former budget. `over_budget` identifies a finite price above it. `insufficient_menu` records missing sites or inadequate accuracy. Costs compare the old fixture hypothetically. The earlier session ended. A new measurement requires separate approval and independent safety review. No command operates equipment.

## What the result assumes

The target is the maximum **slot-mean** drop of one fixed current profile. The verified cold response has an attainable simultaneous upper trajectory. Keep that contract, the original clock, zero-state reset, exact held currents, additive losses and proportionality to the present read current. Each observation is the **difference of three final-slot means**. Start each trajectory from the same state. Use the same history $P$ and final read $I$ for the combined trajectory, finish the history with zero current for the second, and apply only the read after an equal duration at rest for the third.

$$
y=\bar v(P,I)-\bar v(P,0)-\bar v(0,I).
$$

Here $\bar v$ is the mean drop in the final slot. In this model the true difference equals $I R(P)$. The fixture's `error_mv` must bound the error of **this entire contrast**, including offsets, drift, integration and timing. If only three per-arm bounds are known, sum them and cover any additional unbudgeted errors. Rely on cancellation only if separately calibrated. Three independent bounds of ±0.004 mV can permit ±0.012 mV on the difference. Entering 0.004 mV here can wrongly qualify an insufficient meter. Treat unverified calibration, drift or reset as a stop. The checker cannot infer those properties from the files.

The [operating contract](../../docs/carryover.md#bring-another-job) and [decision rules](../../docs/acceptance.md) apply. An instrument that observes every intermediate slot gives a different information problem.

Write $P$ for a prefix of past currents, ignoring extra resting zeros at the beginning. Prefixes entirely in the linear band have zero additional loss. For other prefixes the extra resistance is

$$
R(P)=G(P)+h(P),\qquad 0\le h(P)\le d.
$$

$G$ preserves the order used by Fork. For every admitted retention $r$, form a state by starting at zero and updating $s\gets rs+\max(0,I^2-I_0^2)$ for each current $I$ with band edge $I_0$. If all these states for $P$ are at most their counterparts for $Q$, write $P\preceq Q$. Then $G(P)\le G(Q)$. The residual $h$ may depend on the entire history, is repeatable and vanishes in band. The externally chosen $d$ bounds this residual in ohms. It excludes arbitrary changes in passivity, reset, present-current response or temperature during a measurement.

A scenario with $d=0$ recovers the ordered contract. The audit cannot measure $d$ or infer that a particular device has the constructed mechanism. In particular, the numerical size of the tolerance is conditional on all the assumptions retained here.

## Exact radius and minimum repeat count

Each observed contrast provides a resistance interval $[l_i,u_i]$ by subtracting and adding its worst-case voltage error and dividing by its read current. Include the known zero response at rest. For an active target $P$, let $b_P$ be its remaining voltage headroom divided by present current. Define

$$
W(P)=\min_{i:P\preceq P_i}u_i,\qquad
D(P)=\min_{i:P=P_i}u_i.
$$

An empty minimum is positive infinity. $W$ is the greatest ordered response at the target. $D$ uses only exact repeats.

**Claim 1.** The sharp upper resistance is $\min(D(P),W(P)+d)$. Direct observations bound $R$ itself. Every upper measurement also bounds the ordered component from above. Together these give the stated inequality. The earlier verified order makes $W$ finite at every target and feasible on all recorded histories, including the lower endpoints. Use the ordered bank from Fork to realize those values together. Add the residual at $P$ up to its direct bound or $d$, whichever limits it. No distinct recorded history needs to change.

There is a continuous, finite-memory realization of that change. Pad the histories to equal length with leading zeros. Choose a positive radius less than the distance from $P$ to the in-band cube and each distinct recorded or target prefix in the maximum norm. Multiply the desired height by $\max(0,1-\|X-P\|_\infty/\text{radius})$ on a shift register of that length. This is the response used in [the executable witness](witness.py). For a finite menu one can also include every distinct candidate prefix when choosing the radius. With unlimited residual and no direct upper bound the worst peak is unbounded. The program returns a finite example above the limit.

Thus a target with $D(P)\le b_P$ never needs the order. Every other target tolerates exactly $b_P-W(P)$, including equality. Take the minimum across the latter targets. This gives the largest admissible residual for the whole profile.

**Claim 2.** Require soundness over the enlarged class and continued verification of **every** ordered response compatible with the old evidence, for every allowed error. For each exposed target, defined by $D(P)>b_P$ and $W(P)+d>b_P$, an exact match is necessary. Its read current $I$ and calibrated absolute error $e$ on the complete contrast must satisfy

$$
W(P)+2e/I\le b_P.
$$

Sufficiency follows because an ordered response can report at most $I W(P)+e$. The highest compatible response at that site is then at most $W(P)+2e/I$.

For necessity follow one common transcript. Use the ordered response $W$ and report $I W(P_i)+e$ at each purchased site. An unqueried exposed target can be raised just above its limit while preserving all paid observations. If the match is too noisy, choose the raise small enough to stay below $W(P)+2e/I$ as well. This opponent also fits the common transcript. An adaptive strategy therefore needs every exposed history on that one path. One sufficiently precise repeat of each suffices. Each matched contrast costs one unit and three resets. Different prices, combined observations, shared resets and correlated errors call for separate analysis.

[The Lean 4 proof](OrderMargin.lean) checks the upper endpoint witnesses, sufficiency, a common script, the localized counterexample on arbitrary history labels and the exact fixed-query equivalence. The finite path argument above applies that equivalence to adaptive strategies. The file assumes the supplied order, feasible upper table, error boxes and old passes. It does not formalize the electrical model, continuous extension, parsing or simulator.

This reasoning uses established order constraints, interval identification and adversarial query bounds. Relevant earlier work includes [Stout on isotonic regression](https://web.eecs.umich.edu/~qstout/abs/StrictIso.html), [Lauricella and Fagiano on set membership](https://arxiv.org/abs/2001.07628) and [Bachoc, Cesari and Gerchinovitz on error certificates](https://arxiv.org/abs/2102.01977). The contribution tested here is the conditional repeat criterion for already verified, history-dependent workloads. Priority has not been established.

## Results and limits

[Study plan](plan.json) · [All per-case margins](study.json) · [Replay of unused simulated measurements](replay.json)

The original archive had 61 cold releases. After allowing ordered dependence on history, 29 had verified outcomes, 31 retained a counterexample and one had no possible route with the unused tests. We computed a tolerance for each of the 29 passes. All were finite. The minimum, median and maximum were approximately 0.631, 28.563 and 254.153 mΩ. The minimum belongs to F-4-2. At 1 mΩ, slot 10 can reach 17.008494 mV after rounding up. An unused simulated contrast at that prefix returned zero. The new bound is 16.985494 mV.

| Allowed residual in mΩ | Original passes retained | Reopened | Additional contrasts | Separate reset runs |
|---:|---:|---:|---:|---:|
| 0 | 29 | 0 | 0 | 0 |
| 1 | 28 | 1 | 1 | 3 |
| 2 | 26 | 3 | 3 | 9 |
| 5 | 26 | 3 | 3 | 9 |
| 10 | 24 | 5 | 8 | 24 |
| 20 | 18 | 11 | 24 | 72 |
| 50 | 9 | 20 | 87 | 261 |
| 100 | 4 | 25 | 157 | 471 |
| Unlimited | 0 | 29 | 295 | 885 |

Each row is a separate scenario with the same starting evidence. The costs exclude all previous purchases. The 29 earlier passes used 68 matched contrasts in total, in addition to their earlier calibration and challenge measurements. All quotes fit the unused count and precision of the old simulated menu. On this 29-job subset the other strategy had 363 matched observations. Its transcripts split exactly into the 68 already used and 295 unused matches. Across scenarios these 295 matches are consulted 578 times.

The [second calculation](control.py) recomputed the stress order using Bernstein enclosures, solved difference constraints by shortest paths and checked 1,305,018 subsets including repeated subsets across scenarios. It imports no verification engine. A [further simulation replay](replay.py) reused 295 distinct job and slot pairs from the other strategy. In all 97 reopened job and allowance combinations, those observations restored the bound. The ordered upper response also passed using worst-case reports. Each constructed failure remained exposed even with favorable meter error. Another 29 constructed witnesses cross the exact thresholds by a residual increment of one millionth of a milliohm.

The [supplementary stress test](stress.py) ran 40 fresh synthetic jobs through the original APIs with different schedules, clocks and retention ranges. Across 200 settings, 131 retained their bound and 69 needed evidence. A numerical linear program agreed with 1,045 exact resistance maxima within $10^{-8}$ Ω. It takes the order as input. It supplies a cross-check only.

All comparisons are retrospective or constructed. The workloads recur on six simulated electrical networks. Scenarios share observations and are statistically dependent. The local analyses come from the same project. No new hardware data, outside replication, population inference or general cost advantage has been established.

## Reproduce the addendum

Use a clean checkout with the `extensions` directory. Run the following checks from the repository root.

```sh
python3 -B -S -m unittest -v extensions.order_margin.test_order_margin
python3 -B -S -m extensions.order_margin.study
python3 -B -S -m extensions.order_margin.control
python3 -B -S -m extensions.order_margin.replay
lean extensions/order_margin/OrderMargin.lean
python3 -B -m extensions.order_margin.stress
python3 -B -S -m extensions.build --out work/fork-evidence.pyz
```

Lean uses the repository toolchain. The randomized numerical cross-check needs SciPy. The other Python commands use only the standard library. The build verifies the simulation tables and writes the portable program. Use a new path. The release checksums identify the tested artifacts. [Rights and provenance](NOTICE.md) apply to the source addendum and the portable examples.

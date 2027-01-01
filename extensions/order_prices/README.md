# What evidence can transfer?

[Research note](../../paper/Transfer.pdf) · [Proof in plain text](../../paper/Transfer.md) · [Replay two jobs](../README.md) · [Derived input provenance](../order_margin/NOTICE.md)

**The question.** Given several verified workloads, how many additional measurements are necessary to preserve the old voltage limits under a broader response law? The objective is to retain every still-compatible ordered reference and to protect against all larger-class alternatives consistent with each report. If transfer cannot be justified, choose `unlimited` for the allowed difference between replicas. No sharing then occurs.

The available measurements are independently reset, three-arm contrasts after exact prefixes. Observe only the calibrated final difference. Error is bounded on the complete contrast. Each unit and history has at most one unused offer. A valid lower-bound proof needs an explanation for every record that a cheaper policy could buy. The construction in [Section 3](../../paper/Transfer.md#3--the-price-of-serving-every-ordered-reference) gives a single transcript that forces all sound policies to cover the same points.

## Results on simulated replicas

[Individual plans](../order_margin/study.json) · [Shared prefixes](prices.json) · [Price curves](transfers.json) · [Executable pair](pair.json) · [Lean argument](Spread.lean)

The [initial comparison](scope.json) followed inspection of repeated histories in an existing archive. The [spread calculation](spread.json) followed inspection of the exact-sharing result. This is a retrospective comparison. No new component was measured.

The original benchmark has 96 jobs, 61 cold releases and 29 passes under ordered histories after simulated follow-up. The 29 passes supply 363 active job slots and 291 distinct combinations of network and prefix. Separate new tests are considered only at eligible slots. Each contrast costs one unit and three reset runs. Prices exclude all previous acquisitions, including 68 matched contrasts. They are additional worst-case costs of preserving those 29 passes for surviving ordered devices.

| Allowed residual in mΩ | No sharing | Merge identical demands | Exact sharing | Spread 2 mΩ | Spread 10 mΩ |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 3 | 2 | 2 | 3 | 3 |
| 5 | 3 | 2 | 2 | 3 | 3 |
| 10 | 8 | 6 | 4 | 5 | 7 |
| 20 | 24 | 21 | 13 | 14 | 15 |
| 50 | 87 | 73 | 35 | 36 | 47 |
| 100 | 157 | 135 | 94 | 99 | 115 |
| Unlimited | 295 | 228 | 227 | 228 | 229 |

The merge control takes the unshared plan and deduplicates exact requests within each network. It assumes that the response really is shared. The exact-sharing column also reuses old observations across jobs. Allowing the devices to differ weakens both transfers. Every job retains its own cold response envelope. A group label is assigned before stimulation. It cannot encode upcoming load changes. Different networks never share evidence.

![At 50 milliohms of additional within-job loss, variation between replicas raises the minimum from 35 toward 87 contrasts.](../../assets/pricecurve.svg)

The 35-measurement plan loses the guarantee at a spread strictly above `16845681/12545000` mΩ. At 2 mΩ it leaves one of 363 job slots unprotected. The counterexample in [challenge.py](challenge.py) fits the earlier data and one possible 35-report transcript. Its direct resolving intervals are 0 to 6 µV and 26 to 32 µV. The failure concerns a cap at the old worst-case cold contact. Its existence excludes a universal guarantee. It does not identify the response of an unknown unit.

## How the price is checked

1. The [order calculation](calculate.py) removes redundant leading zeros. For each comparison it checks all retentions using polynomial signs and a separate Bernstein computation. Observations are indexed by job and prefix, with no transfer across the six network groups.
2. The [pricing implementation](transfer.py) counts an observation as shared only when its largest report, readout uncertainty and permitted replica variation together fit every assigned cap. For a given history, the donor with the smallest upper endpoint in any chosen set can handle every feasible cross-replica transfer from that set. The remaining exposed jobs must buy their own reads. Sorting the caps and pricing prefixes gives a minimum in O(n log n) at that history for n offers and targets. This complexity excludes construction of the physical order and any coupling by quotas.
3. The [general panel](panel.py) accepts different integer prices and different permitted meters. When per-job count limits bind, a dynamic program keeps the cheapest partial plan for each remaining quota vector. Its state space can grow exponentially. The search stops after 150,000 candidate transitions and can return `unresolved`. A lower bound exceeding the supplied budget still proves unaffordability.
4. The [inverse calculation](capacity.py) asks how weak a bound the budget can tolerate. Job-specific ordered upper endpoints are the minimum of the local endpoint and the pooled endpoint plus the spread. Coverage can therefore disappear only at finitely many linear thresholds. Equality belongs to the cheaper side. The algorithm searches those exact rational values. Capacity search stops at 150,000 candidate pairs or an unresolved quota comparison. It reports a supported boundary and its right-hand price, an unlimited answer, an insufficient budget, or an explicit unresolved status. Failure of the ordered reference class below the compatibility threshold never earns a pass.
5. The [return checker](returns.py) recomputes the largest admissible simultaneous response. It compares every recorded lower endpoint to that response before accepting any bound. The [model constructor](opponent.py) turns a feasible table into causal continuous response laws using clipped ramps, a shift register and a pointwise minimum across devices. It checks every returned interval and recomputes the frozen profile. The worst response and the least response at each contact are both attainable. The lower test subtracts the spread for a change of unit and the residual for a change of history from each preceding lower measurement. Fork also imposes all target caps at once as an independent feasibility check. If a reading forces a failure at a frozen contact the panel stops without requiring every purchase.

The [Lean 4 file](Spread.lean) verifies the transfer triangle inequality, upper-bound implication, common reports, simultaneous lift, construction of a strict gap in a finite family, equivalence for fixed queries mandatory self-test implication and transfer of a lower reading that forces a breach. The premise supplies a feasible ordered maximum with upper anchors. The continuous extension, adaptive path argument, electrical reduction, quota optimizer and implementation are outside this formalization. The file [OrderMargin.lean](../order_margin/OrderMargin.lean) handles the one-device specialization.

## Reproduce

The standard-library commands operate from a source checkout on Python 3.11 or later. The second implementation imports no Fork engine or pricing code. It builds capacity from the maximum over legally chosen subsets of the minimum per-target threshold, using a separate interval calculation of the history order. It checked 200 price jumps and 90 listed prices by evaluating 3,311 subsets across nine settings. It also checked the 21 prior C contrasts, the proposed 35-report transcript and the new disjoint intervals. These are separate computations by the same project.

```sh
python3 -B -S -m extensions.order_prices.calculate
python3 -B -S -m extensions.order_prices --study
python3 -B -S -m extensions.order_prices.challenge
python3 -B -S -m extensions.order_prices.control
python3 -B -S -m extensions.order_prices.integration
python3 -B -S -m unittest discover -s extensions -t . -v
```

The integration run reconstructs the 29 verified records from the original decisions. It checks 15 portfolio prices across the six network groups through the general user API. [The individual audit](../order_margin/README.md) includes its own reconstruction. The core study and upstream data are described in [the reproduction guide](../../docs/reproduce.md).

With the pinned Lean toolchain and an environment containing SciPy, run the formal and numerical checks separately.

```sh
lean extensions/order_prices/Spread.lean
lean extensions/order_margin/OrderMargin.lean
python3 -B -m extensions.order_prices.optimization
python3 -B -m extensions.order_margin.stress
```

The [paired linear programs](optimization.py) use 24 generated groups of two or three devices and four stress settings, with a fixed retention per group. They construct both the ordered reference and a perturbed response, constrain the two systems to admit identical purchased reports, and maximize a candidate breach. Every permitted purchase subset is considered. The 1,408 subsets required 6,807 LP solves with early exits. The prices and refusals agreed in all 96 cases. There were 26 immediate passes, 47 proposals and 23 cases without enough allowed acquisitions. These are checks at a tolerance of 10⁻⁸ Ω. They share the initial verified job records, and do not replace a rational proof.

The unit tests also compare 1,500 small weighted problems against exhaustive subset search, 240 quota-coupled panels against direct enumeration and a separate 20,000-label purchase calculation. The large check covers one abstract incidence problem only. It does not time the full verification path.

## Limits of the comparison

The six network groups are simulated. Workloads derived from the same original source repeat. No population inference, external custody, physical cost reduction or external adoption is established. The common response premise needs independent evidence. No matched-compute contest with a live engineering agent has been run. Earlier controls and negative outcomes are in the [main report](../../paper/Fork.pdf). It would be invalid to credit an algorithm alone for savings that depend on a tighter physical assumption.

The study data, adapted histories and figures are subject to [CC BY-SA 4.0](../../data/current/LICENSE.txt) with [attribution and changes](../order_margin/NOTICE.md). The additional code is MIT licensed.

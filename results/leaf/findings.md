# Transfer to another test article

The [restoration command](../../docs/reproduce.md#restore-the-archived-studies) reconstructs the original per-record files named below in this directory. The public checkout includes the study digests and summaries.

The [published Leaf archive](../../data/leaf/README.md) contains three low-current HPPC files at nominal 10, 25 and 40 °C. Ten step-6 discharge pulses per file give 30 cases on one 2013 Leaf cell. There is no matched population of independent rigs. Use the previous REST row as reference, the 0.5 s row as pilot and the native 8 s voltage as the outcome.

The [transfer plan](../../research/leaf-plan.json) predates the follow-up and target lookups. It was written after the Panasonic study exposed a stopping error. We froze all 390 choices per policy (`assignments.json`) before looking up the candidate rows. All action projections (`predictions.json`) were frozen before the target lookup. Each block of 13 threshold decisions uses the same five interval calculations for its pulse. It is one observation, not 13 trials. Inputs are public, with no independent custodian.

## Main result at 3.2 V

All 30 measured values passed, so this cannot test whether the methods detect low voltage. All selectors had zero false decisions. Six cases were already resolved at the pilot. A fixed 1 s reading resolved the other 24 for one unit each. The revised Triage policy spent 256 units on the same 24 cases. **The simple rule was over ten times cheaper on this operating condition.** The result is adverse for the proposed selector.

| Policy | Correct / 30 | Added reads | Wait units | Mean width in mV |
|---|---:|---:|---:|---:|
| Pilot | 6 | 0 | 0 | 962.00 |
| 1 s | 30 | 24 | 24 | 315.67 |
| 2 s | 30 | 24 | 72 | 226.80 |
| 4 s | 30 | 24 | 168 | 195.79 |
| 6 s | 30 | 24 | 264 | 184.61 |
| Uniform | 30 | 24 | 132 | 230.72 |
| Matched to Triage | 30 | 24 | 256 | 185.47 |
| Trained | 30 | 24 | 264 | 184.61 |
| Guard | 26 | 20 | 176 | 290.11 |
| Detect | 16 | 10 | 102 | 704.34 |
| Decide | 20 | 14 | 146 | 603.78 |
| Triage | 30 | 24 | 256 | 185.43 |

Guard separates a strong pass and strong fail. Detect distinguishes a strong failure from any pass. Decide demands that a clear pass is also distinguishable from any at-or-below-floor voltage. An impossible promise yields no purchase in these three policies. Triage tries both, detection, then acceptance, falling back to the latest sample if none offers a positive proved purchase. Learned uses the warm-only Panasonic neighbors at each floor. With fewer than 12 eligible neighbors, it uses all available neighbors and skips when none exist. Matched permutes Triage actions among the initially unsettled cases within file and voltage threshold.

## Threshold sensitivity

Across the fixed 3.0 to 4.2 V sweep, using 0.1 V spacing, the average correct counts per floor were 29.15 for the 6 s rule, 29.00 for the trained policy, 28.92 for the cost-matched control and 28.77 for Triage. The corresponding mean counts of missed violations were 0.385, 0.462, 0.444 and 0.538. All 30 endpoints remained in their intervals. The complete results (`score.json`) give every file, action mixture, interval, absolute prediction error and floor. These are descriptive summaries of reused recordings. Differences do not establish superiority on a future device.

The main implication is that a worst-case information price can be useful even when using it as a default acquisition policy is inefficient. Record both the conditional price and actual outcome. If throughput matters, compare against the simplest early check on another device before adopting the policy.

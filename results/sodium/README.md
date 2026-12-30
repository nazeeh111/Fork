# A different chemistry exposes a cheap fixed rule

Using the same development table and the previously chosen transport policy, Fork evaluated all 80 indexed discharges in a separate public archive of sodium-ion cells. Three cell identifiers occur across eight files. This is a retrospective test of transfer to another apparatus and chemistry. The 2.5 V floor is an illustrative design requirement.

**Fixed index 3 had the lowest assigned loss among conditional rules.** It reached the same 77 correct decisions as Transport for 98 versus 140 wait units. A learned forest found all 80 outcomes by spending 302. The unguarded single-relaxation point strategy classified all 80 at Transport’s 140 waits, with 49 fits and 31 pilot fallbacks. Scored under the same costs it would earn 0.04375 per start, better than 0.068125 for index 3. It provides no conditional certificate.

## Registered comparison

A free reference and pilot, then at most one additional row. Query index j means row 5j within the pulse. Index 10 is reserved. The timing audit found the endpoint 5,052–5,053 ms after the last reference, with offsets from the nominal clock of up to 53 ms. The experiment concerns recorded indices. Measured discharge currents across the ten selected rows ranged from −2.099 to −0.7459 A. The records contain 2,027,611 data rows with one repeated initial header removed. All 80 endpoints were available. Twelve violated the primary floor.

| Rule | Correct | Missed | Reads | Wait | Loss per start |
|---|---:|---:|---:|---:|---:|
| Pilot only | 31 | 3 | 0 | 0 | 0.61250 |
| Fixed index 2 | 72 | 2 | 49 | 49 | 0.11531 |
| **Fixed index 3** | **77** | **2** | **49** | **98** | **0.06813** |
| Fixed index 8 | 80 | 0 | 49 | 343 | 0.10719 |
| Guard | 69 | 3 | 40 | 239 | 0.21219 |
| Gaussian D-optimal | 80 | 0 | 49 | 392 | 0.12250 |
| Information about model | 77 | 2 | 49 | 320 | 0.13750 |
| Information about sign | 40 | 3 | 11 | 20 | 0.50625 |
| Eliminate opposing pairs | 36 | 3 | 11 | 12 | 0.55375 |
| Learned raw rewards | 75 | 2 | 49 | 82 | 0.08813 |
| Learned forest | 80 | 0 | 49 | 302 | 0.09438 |
| Rescaled rewards | 77 | 2 | 49 | 140 | 0.08125 |
| Uniform, expectation | 77.25 | 1.38 | 49 | 220.5 | 0.10328 |
| Matched allocation, expectation | 75.225 | 1.5 | 49 | 140 | 0.10344 |
| Transport | 77 | 2 | 49 | 140 | 0.08125 |

None of the conditional rules made an incorrect binary call. Transport abstained on three episodes including two violations. Its mean interval width was 458.025 mV, and all 80 measured endpoints were covered. All ten-row records passed the original 5 mV compatibility check. A constant pilot point prediction made two false passes and gave mean absolute error 10.455 mV. Fitting one relaxation to the purchased rows reduced mean absolute error to 8.065 mV. The midpoint of the conditional intervals gave 210.942 mV. These estimates address different questions.

At a 3.2 V floor, Transport correctly decided 78 with no wrong calls and two missed violations, costing 60 waits. The single fit made one false pass. At the 2.5 V floor with an increased 25 mV residual, Transport decided 74 correctly for 189 waits. The sensitivity runs reuse the primary pulses.

## Units of comparison

The programs all have access to the same 121 development profiles and eight paid indices. The direct action learner averages old rewards. The forest uses 24 randomized regression trees, fit to the full vector of rewards on 7,986 relabelled contexts. Neither receives an assessment label during training. The proposed rule rescales development responses before projecting the endpoint, as in the [Samsung study](../arts/README.md).

For each information rule we use 12 equally weighted rescaled profiles. The Gaussian design score is information in bits, one half of the base-two log determinant reduction. For rescaled variance V and error radius e, the score is 0.5 log₂(1 + 3V/e²), using a scalar Gaussian update with matched noise variance e²/3. Model and label information use piecewise integration of uniform error bands over the response line. The crossing-pair rule estimates the expected fraction of pairs with opposing development labels that would lose compatibility. It is a one-step decision-region control. Each subtracts the registered 0.025 per wait in its own score units. These choices and fitting time differ across rules. They form a shared-access comparison, with no compute-efficiency claim. Model information and certificate yield can disagree even on a noiseless fixture. Rescaled rewards and Transport chose the same actions in all three conditions.

A [post-review sensitivity check](../transfer-controls.json) doubles only the determinant score while holding the wait penalty constant. No primary action changes. Four choices change at each alternate condition. At 3.2 V and 5 mV residual the doubled score gives 77 correct at 203 waits, compared with 74 at 197. At 2.5 V and 25 mV residual it gives 68 at 363, compared with 67 at 357. The table uses the original score.

| Device | Starts | Transport correct | Transport waits | Index 3 correct | Index 3 waits |
|---|---:|---:|---:|---:|---:|
| 1 | 20 | 18 | 55 | 18 | 32 |
| 2 | 50 | 49 | 69 | 49 | 56 |
| 3 | 10 | 10 | 16 | 10 | 10 |

Device 2 supplies 50 of the 80 pulses. Index 3 has lower assigned loss on each device, yielding a two-sided sign comparison of 0.25. Comparisons against the best observed fixed rule are descriptive and susceptible to selection. All eight fixed rules, the eight sign configurations and 27 ordered three-device resamples are retained. There is no test of an LLM or an independent laboratory adoption.

[Study plan](../../research/sodium-plan.json) · [Locks](locks.json) · [All scores and resamples](summary.json) · [Source attribution](../../data/sodium/README.md)

The measurement source is [MaxMax-embedded’s CC0 Hakadi study](https://github.com/MaxMax-embedded/hakadi_soidum_ion_18650/tree/a13c42d6191927a813bdb9e4ea525579c1c8a130/Measurement_Data/HPPC_Test). After `python -B -m tools.restore --download`, run `python -B -S -m bench.sodium_audit --full`. The archive is public. The two local digests distinguish assignments from predictions and posterior scoring. They cannot establish external custody.

# Which reading is worth buying?

A deployment choice was fixed before loading the eligible readings. It had to say which voltage to read, using only the preceding reference and the first loaded sample. All results here are **retrospective**. No equipment was operated. The observation time in this archive is a row index. Physical latency cannot be inferred.

## Outcome at the registered floor

Does the tenth loaded voltage reach 3.650 V? Assume an absolute residual of 5 mV on each voltage drop, including the target. The prior uses 121 development pulses from a different laboratory. It selects the 12 nearest references and initial drops, rescales each historical profile to the new pilot, and counts how many would support an unconditional threshold verdict under the shape assumption. Transport chooses the highest estimated fraction less 0.025 per index waited. The public label `Transport` denotes this procedure. Its forecast can be wrong. Only acquired evidence enters the decision.

| Acquisition rule | Correct | Missed violations | Abstentions | Paid requests | Wait units | Loss per start |
|---|---:|---:|---:|---:|---:|---:|
| Free pilot | 283 | 17 | 255 | 0 | 0 | 0.47222 |
| Minimum clear-margin cost | 457 | 17 | 81 | 181 | 818 | 0.18787 |
| Two-extreme information | 461 | 17 | 77 | 256 | 256 | 0.15444 |
| Fixed index 3 | 490 | 13 | 48 | 256 | 512 | 0.11259 |
| Fixed index 5 | 510 | 10 | 28 | 256 | 1,024 | 0.09926 |
| Fixed index 9 | 520 | 7 | 18 | 256 | 2,048 | 0.12815 |
| Uniform index, expectation | 504.13 | 10.63 | 33.88 | 256 | 1,152 | 0.11606 |
| Same allocation, permuted | 464.59 | 14.65 | 73.41 | 244 | 423 | 0.15553 |
| Nearest-neighbor action value | 512 | 9 | 26 | 256 | 769 | 0.08375 |
| **Transport** | **507** | **10** | **31** | **244** | **423** | **0.07699** |

The table has 540 starts, 538 endpoints, 295 observed violations and two censored records. None of these single-query rules made a wrong binary call. Missed violations are included among the abstentions. Transport correctly decided 285 violations and 222 passes. Its 244 requests include an unavailable reading. Loss charges one per unresolved observed endpoint, five per false rejection, ten per false pass and 0.025 per index waited. The denominator is all starts, including censored ones. Wait is charged even for a missing reading. The randomized rows are exact expectations rounded for display. The paired allocation control redistributes the proposed schedule within each file over initially ambiguous starts, including skips. It matches both paid counts and waits. Each method has the same possible queries and budget ceiling. Computation and realized spending differ.

Transport used 346 fewer wait units than the direct learner at the cost of five fewer correct decisions. Charging less than 5/346 per wait would reverse that loss comparison. For a separate reader granted every intermediate row, stopping at the first proof or conflict gave 520 correct and 18 open at 509 requests and 509 waits. This reader has a larger measurement allowance. The retrospective proof subset retains 237 additional readings on conclusive observed episodes. Past charges still count.

## Three cell labels constrain interpretation

| Label | Observed / starts | Violations | Correct | Missed | Paid requests | Wait |
|---|---:|---:|---:|---:|---:|---:|
| DNN01 | 179 / 180 | 97 | 169 | 2 | 83 | 150 |
| DNN02 | 179 / 180 | 99 | 168 | 4 | 79 | 132 |
| DNN03 | 180 / 180 | 99 | 170 | 4 | 82 | 141 |

On all three labels Transport had fewer correct decisions than the learner, with lower assigned loss. For both contrasts the exact two-sided cell sign comparison gives 0.25, its smallest possible value. All eight sign configurations and 27 ordered cluster resamples are recorded for each primary comparison. They are descriptive. Repeating hundreds of conditions on three devices cannot establish a general ranking or a low population failure probability.

Transport’s recorded intervals contained 538 of 538 targets, with a mean width of 662.915 mV. These wide conditional sets are weak point predictions. On the 243 acquired pairs with endpoints the constant pilot had mean absolute error 23.206 mV, a single positive relaxation 16.116 mV, and the verified interval midpoint 30.559 mV. This comparison is conditional on purchase. Treat the intervals as deterministic outer limits, without a probabilistic calibration claim.

The same policy decided 524 correctly at 3.2 V and 508 at 3.8 V. Increasing the assumed residual to 25 mV at 3.65 V reduced the count to 460 and increased missed violations to 31. These tests reuse the same records.

## The model failed once

[The conflict receipt](cases/DNN01_HPPC_2C_20amb-p20/proof.json) identifies rows 2, 7 and 10. The least extra common residual is 250 µV. The original decision correctly predicted a floor breach. The later observations nevertheless rule out every curve in the original class. The new radius is a diagnosis and was never used to rescore. Horizon 11 on the audit fixture permits all ten observed rows to enter its compatibility check. There is no eleventh-row prediction.

Three other stored cases reproduce a [verified threshold](cases/DNN01_HPPC_1C_20amb-p10/update.json), a [falsification](cases/DNN01_HPPC_1C_20amb-p11/update.json) and an [abstention](cases/DNN01_HPPC_2C_20amb-p06/update.json). The last case excludes both clear margins, yet its interval crosses the threshold. That is an important difference for a release gate.

## Reproduction and attribution

[ARTS-Lab, Dataset Electrothermal Deformation Characterization for Samsung 30Q Cell](https://github.com/ARTS-Laboratory/Dataset-electro-thermal-mechanical-characterization-for-Samsung-30Q/tree/aa8953e02d925a3308d1690ffb7c123a46b23206/data/HPPC/dataset-2). [Input manifest](../../data/arts/index.json) and [attribution](../../data/arts/README.md). Adapted measurements and their tabulations here are distributed under [CC BY-SA 4.0](../../data/arts/LICENSE.txt). The conversion selects current transitions, rounds to microvolts, subtracts a reference, groups pulses and computes decisions. The training archive is [Phillip Kollmeyer, 2018](https://doi.org/10.17632/wykht8y7tg.1), CC BY 4.0.

The 27 original files total 2,488,005 data rows. On the first ten available loaded rows per onset, including both short records, the current ranged from −6.1068 to −1.4771 A. The [current audit](../transfer-controls.json) counts 517 excluded runs of 541 rows in the background band. The onset rule gave 21 and 19 starts for the first cell at 1C in the 20amb and 30amb files, and 20 in each remaining file. We kept both short starts, one ending after the first loaded row and the other after eight. Selection uses the current channel. The selector never receives file identifiers, cell history, images or temperature.

[Study plan](../../research/arts-plan.json) · [Locks](locks.json) · [Aggregate and per-file scores](summary.json) · [Independent checker](../../bench/arts_audit.py) · [Host monitor record](native.json)

After `python -B -m tools.restore --download`, run `python -B -S -m bench.arts_audit --full`. The check recreates assignments, all candidate intervals, outcomes and scores from original files. The separate integer checker forces each endpoint by a forward slope construction and then verifies why a tighter bound is impossible. It checks 9,702 sparse intervals and 9,702 prefix forecasts, which reuse many of the same readings. Stage hashes record the local procedure. The data were publicly available throughout.

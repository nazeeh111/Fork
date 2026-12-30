# Frozen battery replay

Published BIT-EIS measurements. The load target is derived. No loaded waveform or new trial.

Correct includes the single fit's guesses. Every other method must supply a universal certificate. Missed violations include abstentions. Coverage compares a deterministic interval with a noisy two-frequency proxy, and excludes cases lacking finite bounds. Expenses are marginal credits after the common three-tone pilot.

| Selector | Correct / 71 | Decisions | False releases | False rejects | Missed violations | Extra tests | Credits | Credits / correct | Covered / finite | Median width, mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fork | 57 | 57 | 0 | 0 | 3 | 19 | 43 | 0.754 | 39/63 | 0.60025 |
| No query | 42 | 42 | 0 | 0 | 3 | 0 | 0 | 0.000 | 41/63 | 0.746282 |
| Random | 55 | 55 | 0 | 0 | 3 | 21 | 67 | 1.218 | 39/63 | 0.652245 |
| D-optimal | 48 | 48 | 0 | 0 | 3 | 21 | 68 | 1.417 | 41/63 | 0.746282 |
| Goal c-optimal | 54 | 54 | 0 | 0 | 3 | 21 | 44 | 0.815 | 37/59 | 0.742276 |
| Pair discrimination | 56 | 56 | 0 | 0 | 3 | 21 | 76 | 1.357 | 39/63 | 0.652245 |
| Minimax grid | 59 | 59 | 0 | 0 | 3 | 21 | 60 | 1.017 | 39/62 | 0.589946 |
| Model falsification | 59 | 59 | 0 | 0 | 3 | 21 | 53 | 0.898 | 40/63 | 0.568972 |
| Decision edge cut | 59 | 59 | 0 | 0 | 3 | 21 | 42 | 0.712 | 39/63 | 0.652245 |
| Learned Q | 60 | 60 | 0 | 0 | 3 | 21 | 63 | 1.050 | 40/63 | 0.554419 |
| Single fit | 68 | 71 | 2 | 1 | 2 | 21 | 68 | 1.000 | — | — |

## Identifier-level effects

Difference in correct fractions, Fork minus the other method. Each identifier gets equal weight. The percentile endpoints use all 27 draws of three identifiers with replacement. The two-sided sign test enumerates all eight sign configurations and presumes sign exchangeability. With three identifiers the minimum two-sided p is 0.25. These are descriptive sensitivities.

| Comparator | Three paired differences | Mean | 95% resampling range | Sign p |
|---|---|---:|---|---:|
| No query | [0.181818, 0.222222, 0.227273] | 0.210438 | [0.181818, 0.227273] | 0.25 |
| Random | [0.045455, 0.037037, 0.0] | 0.027497 | [0.0, 0.045455] | 0.5 |
| D-optimal | [0.136364, 0.111111, 0.136364] | 0.127946 | [0.111111, 0.136364] | 0.25 |
| Goal c-optimal | [0.045455, 0.037037, 0.045455] | 0.042649 | [0.037037, 0.045455] | 0.25 |
| Pair discrimination | [0.0, 0.037037, 0.0] | 0.012346 | [0.0, 0.037037] | 1.0 |
| Minimax grid | [0.0, 0.0, -0.090909] | -0.030303 | [-0.090909, 0.0] | 1.0 |
| Model falsification | [-0.045455, 0.0, -0.045455] | -0.030303 | [-0.045455, 0.0] | 0.5 |
| Decision edge cut | [-0.045455, 0.0, -0.045455] | -0.030303 | [-0.045455, 0.0] | 0.5 |
| Learned Q | [-0.045455, 0.0, -0.090909] | -0.045455 | [-0.090909, 0.0] | 0.5 |
| Single fit | [-0.181818, -0.148148, -0.136364] | -0.155443 | [-0.181818, -0.136364] | 0.25 |

## Above-limit cases

| Sweep | Target, mW | Why no determination | Selected | Interval, mW |
|---|---:|---|---|---|
| g03-r00 | 11.907199 | ambiguous | search_incomplete | ['10.81399964', '13.12729172'] |
| g05-r06 | 12.459741 | inconsistent | not_requested | — |
| g11-r00 | 12.079504 | ambiguous | sweep-f25 | ['11.52744631', '12.93879541'] |

With only three violations, a constant pass guess already gets 68 of 71 right. None of the checked selectors supplied a universal violation decision. No comparative superiority, tenfold cost reduction or empirical safety rate follows. The complete file includes every action, every miss, counts by cell, sensitivity excluding near-threshold cases, and numbers of solver calls.

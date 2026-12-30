# Corrections to the frozen evaluation

The original plans, forecasts, source snapshots and score files remain byte-identical. Use this note with [the first audit](review-initial.md), [instrumented counts](../results/accounting.json), [matched outcomes](../results/paired.json) and both score tables. No dropped run, changed threshold, reselected measurement or additional acquired response is incorporated into either primary result.

## What a cost means

The battery plan's wording about unresolved cases was ambiguous. Only a skipped observation costs zero. All four paid Fork measurements that ended ambiguous were charged, costing eight credits in total. The cost is incremental over the three initial frequencies. It does not convert database lookups to laboratory seconds. The recorded actions and outcomes, including both skipped cases among the 21 ambiguous pilots, are unchanged.

| Study | Receipt LPs | Other LPs | Total LPs | Nonnegative least-squares fits |
|---|---:|---:|---:|---:|
| BIT-EIS | 2,417 | 1,120 training and 147 ranking | 3,684 | 3,312 |
| Synthetic boards | 4,484 | 96 grid controls | 4,580 | 1,728 |

The initial optimization accounting omitted the fits and board grid controls. [The instrumented rerun](../bench/accounting.py) intercepted SciPy LP and NNLS calls to regenerate every policy score computation, checking policy selections and numerical forecasts. Each one-pole profile tests 36 frequencies. The battery split requires 21 common profiles and 71 plug-in forecasts. The board panel requires 48 profiles and two grid LPs per case. Of the 2,417 battery certification LPs, 1,016 belong to the common pilot. The rest follow the distinct purchased actions. LP and NNLS calls are different units of work. An LP count is not a time, energy or FLOP measurement.

The comparisons share the same pilot evidence, action permissions and ceilings within each panel. Feature computation and verification are shared across selectors. Actual expenditure varies with stopping. Offline training and the single-fit's extra forecast are charged separately in this accounting. A count does not demonstrate identical per-method compute. No speed or efficiency superiority is claimed.

## What the scores mean

The 71 battery cases include 42 verified, 21 ambiguous and eight inconsistent pilots. All 71 initial no-relaxation models were rejected. Of the ambiguous cases, six had a three-credit adaptive lower bound, seven had two, seven had four and one had zero. A zero lower bound can mean the proof is weak. The counts concern the specified precision criterion. They do not show that buying one reading always resolves a threshold decision.

The original plan described the short sweeps imprecisely. g09-r01 and g13-r01 each have 41 samples. They omit **ten** points below 1 Hz relative to the 51-sample sweeps. None enters the comparison. The longer standalone example keeps an optional over-budget test below 1 Hz.

The passivity-only board method paid for both operating frequencies on 39 cases and only b on nine. It used direct evidence, not accurate extrapolation from neighboring frequencies. The full and fixed methods gave identical decisions on all 48. The full method was cheaper on ten, costlier on twelve, and tied on 26. All four false releases by the full method occurred on high-Q cases with two guard readings and no additional purchase. The preliminary grouping classified 32 constructed designs as in-range. The second circuit solver found a 73.3605 kHz pole in board 12, above the 60 kHz cap. We preserve the planned 32/16 split and add a separate 31/17 split with explicit in-range representations.

## Reproduction details

- Forecast runtime for the primary study was Python 3.12.16, NumPy 2.5.5 and SciPy 1.18.1. Original board scores used Python 3.14.7. ngspice 47 generated the synthetic AC readings.
- Python 3.12 and 3.14 disagreed only in last digits of some independent floating-point cross-checks on this host. The release checks the published file digest first. It then allows an absolute difference no larger than 10⁻⁹ in mΩ or mW for the redundant nodal diagnostics. Every decision, price, stored reference loss and forecast remains exact. [The code](../bench/score_boards.py) confines this tolerance to named fields.
- The package now binds the public checker after the module loads. The two import orders reported by the reviewer are tested in new interpreter processes. The board report follows its immutable forecast-row sequence even when canonical JSON sorts its dictionary keys.
- The original registered code remains in the battery archive ([restore](../docs/reproduce.md#restore-the-archived-studies) `results/bit-sources.zip`) and the board archive ([restore](../docs/reproduce.md#restore-the-archived-studies) `results/boards-sources.zip`). They are historical snapshots. Use the current package to check the original receipts. New runs write to new folders. Exact reruns of the historical snapshots should use their recorded Python versions and invocation order.

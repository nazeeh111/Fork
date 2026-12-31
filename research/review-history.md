# Review of the history-dependent comparisons

An initial read-only review checked 66 pinned files. Its verdict was **WARN**, provisional. The reviewer used a separate context from the same model family. That is internal scrutiny. Reproducing an independently implemented computation is distinct from external experiment replication.

## The denominator of a guarantee

The original ordered-history summary counted 49 guarantees on the 61-case cohort. It counted only cases with a newly priced plan, missing six that already satisfied the claim with a compatible reference. They were A-3-2, A-4-2, B-3-2, B-4-2, E-3-2 and E-4-2. Each still has a checked release, unchanged reads and no additional bill.

The [corrected accounting](../bench/revisit.py) tests that a no-purchase release has a compatible reference and stores price zero. The [separate control](../bench/history_reference.py) derives the price from its own interval construction and checks both cohort partitions.

| Cohort and assumption | Immediate | Positive price | No guarantee | Total |
|---|---:|---:|---:|---:|
| All, ordered | 6 | 49 | 6 | 61 |
| All, independent | 0 | 55 | 6 | 61 |
| Earlier refusals, ordered | 0 | 49 | 6 | 55 |
| Earlier refusals, independent | 0 | 49 | 6 | 55 |

## Which courses of measurements stopped early?

The [study plan](revisit-plan.json) requested early stops. Their costs were included, but there was no aggregate count. A service plan stops early when its paid acquisitions are fewer than its finite guaranteed price. This occurred on 17 ordered and 27 independent jobs. Both counts derive from the individual transcripts and are checked under both denominators.

The [revised results](../results/carryover/revisit.json) and [optional continuation](../results/carryover/opportunity.json) preserve all readings and terminal decisions. The six zero-count records, the totals and the resulting input digest changed. The amended [ledger](carryover-evidence.json) adds twenty accounting fields and three executable-model checks to the 74 in the review. No acquisition recommendation, price paid, outcome, branch count or release changed. The initial 55-job comparison was unaffected.

## Review boundaries

The reviewer recomputed the interval controls, coverage checks, simulated responses, budgets, negative cases and gates. It did not independently run the entire upstream reconstruction, Lean proofs, physical devices or fresh external simulators. The [workload study](../results/carryover/README.md) is simulation only. The [small constructed example](../examples/carryover) is a mathematical test. The standalone predictor and subsequent accounting tests were added separately and are covered by local checks. The initial findings remain recorded in the [audit](../EXPERIMENT_AUDIT.json).


## Recheck of executable responses

A second context reviewed 47 pinned files and returned **PASS** on target provenance, units and costs, numerical traceability, execution, boundaries and classification. The same-family review is provisional. It confirmed all four service summaries and both counting corrections. It checked the 97 history claims, 122 service prices, 59 optional prices, 538 follow-up contrasts and 660 decision states. It used the archived cold bounds as premises. It did not reproduce upstream cold inputs, every first-stage control, fresh simulator runs, file exports or the Lean build.

The reviewer compared calculated arm differences with the paid intervals for 55 mixture pairs and 68 matched-history pairs. All fitted within the declared error. The check concerns pairs compiled at different stages of repeated workloads. It is not a sample of 123 distinct devices. The same exercise recovered the two first-stage predictions for D-2-3 after its fourth matched measurement and the sixth-step upper bound. The workload claims remain simulation only.

The example `matched-high.json` supplies a 0.30 mV follow-up. It excludes both of the earlier example responses. A broader history family can accommodate it. The newly compiled pair fits all three observations and both responses exceed the voltage ceiling. A pair of witnesses must never be treated as exhaustive.

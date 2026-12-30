# Additional review of the timing and pulse experiments

Original same-family review, provisional. The private log paths are retained in the review text. [The dated host C record](../results/native.json) provides a portable rerun log. [The corrected derivation](score.md) distinguishes the two interfaces.

**Overall WARN.** All 61 pinned digests matched. The adverse acquisition results and mathematical deadlines reproduce. One medium-severity reporting issue affects the claimed reduction in readings.

| Item | Verdict | Evidence |
|---|---|---|
| A. Provenance and split | PASS | Independently decoded five MAT and three CSV records. All 126 warm, 137 cold and 30 Leaf starts, masks, locks, training utilities and action choices matched. `tools/read_pulses.py:107–146`, `tools/read_leaf.py:55–84`, `bench/pulse.py:216–283`, `bench/leaf.py:106–227`. Public retrospective files cannot establish external blinding. |
| B. Units and scoring | PASS | Recomputed 2,466 Panasonic policy outcomes and 4,680 Leaf policy-floor outcomes, including weighted controls, censoring, paired errors, costs and per-file totals. Fork scored 79 correct, 13 misses and 433 waits at 5 mV. Leaf’s 1 s rule and Triage both scored 30 correct at 24 and 256 waits respectively. `bench/pulse_score.py:82–248`, `bench/leaf_score.py:102–142`. |
| C. Traceability | WARN | `research/score.md:1–3` suggests a four-to-two measurement reduction. `results/code-tree/tn10-p13/filter.h:10–15` requires four valid codes, but lines 16–44 use **only ticks 2 and 5** in decisions. All five leaves have zero middle weights. Describe the gain as replacing a five-leaf tree with one minimum-weight affine score and removing two interface requirements. |
| D. Execution | PASS | Independently reconstructed all three expected-output hashes. Both optimization levels are logged in `work/firmware.log:1–3`, `work/digital-rerun.log:57–59`, `work/code-tree-rerun.log:7–9` and `work/tiny-score.log:1–3`, including 25,010,001 pairs. No material dead metric found. |
| E. Scope and parity | PASS | Checked all 56 continuous lower bounds, stream, clock and ADC upper inequalities, 135 clock count obstructions, integer transcripts, five leaf bounds, short-score witnesses and polynomial identities. The 44 unchanged deadlines and 11 delays hold. All 45 original runs, 15 regenerated runs and 80 detuning records reconcile, including 328 network checks and ratios 20.63, 13.38 and 1.70. `bench/matched.py:28–46,77–118`, `bench/detune.py:66–141`. Single CPU timings remain descriptive. |
| F. Classification | PASS | Archived endpoint voltages are `real_gt` for the indexed voltage only. Assumed sensing and error models and constructed stress tasks are `synthetic_proxy`. The two ngspice traces are `simulation_only`. No prospective hardware or human evaluation. |

**Resolution test for C.** For a valid drop \(D_k=665.21+11.78k\) mV, codes \((3345,3329,3317,3300)\) at ticks 2–5 fit the error bounds. The old tree returns 2, while the short score is 3255 and returns 1. The endpoint is 3175.88 mV, between the two clear classes. Both rules meet the same guarded guarantee and can differ within that gap. The revised description should distinguish this from identical outputs or reduced information requirements.

I used read-only independent checks and supplied logs. I did not run project code, compilers, Lean, simulation or instruments, or independently measure historical CPU time. No files changed.

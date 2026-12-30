# Does initializing the search at operating frequencies help?

This is a post-score solver study. It measures CPU work needed to find two certified networks. It cannot show a reduction in hardware costs or prove how common a mechanism is. Operating frequencies, bands, Q, component errors and workload are public inputs. The same independent checker accepts or rejects every result.

## Starting support on separated tones

The [plan](seeding-plan.json) came after the [octave construction](order.md) exposed sensitivity to initialization. Five tone counts and three seeds produce 15 irregular tests. Each has a known analytical solution. Every method gets exactly n starting locations including the two band endpoints, and eight exchange rounds per objective. The random support is uniform in frequency. The operating-tone support exploits a structural advantage on this family. All three use the same solver. Process CPU timings exclude initialization of the numerical library. Ordering was randomized within each case. A single timing per method and case is descriptive.

A regression test found that rounding a band endpoint into its own interval added one site on five inputs under all three rules. We kept the original source ([restore](../docs/reproduce.md#restore-the-archived-studies) `results/seeding-sources.zip`) and [timings](../results/seeding/summary.json), fixed the grid and regenerated all 15 affected assignments. [The corrected table](../results/matched/summary.json) retains ten unaffected groups and replaces exactly those five groups. Every count, range and submitted certificate is replayed.

Each cell below gives verified opposing pairs out of three, then median generation CPU milliseconds across all three runs, including failures.

| Tones | Geometric | Uniform | Operating tones |
|---:|---:|---:|---:|
| 6 | 3 · 170 | 3 · 183 | 3 · 21 |
| 8 | 3 · 689 | 3 · 608 | 3 · 32 |
| 10 | 2 · 1792 | 0 · 2448 | 3 · 48 |
| 12 | 0 · 4655 | 0 · 5972 | 3 · 123 |
| 16 | 0 · 31931 | 0 · 29826 | 3 · 1218 |

All 15 operating-tone runs found both witnesses in 30 linear programs altogether. Geometric found eight in 208 solves. Uniform found six in 164. Missing pairs were unresolved. The **median paired generation-time ratios** over joint successes were 20.63 for geometric divided by workload on eight cases and 13.38 for uniform divided by workload on six. The three six-tone cases were all below 10×. Ratios are conditional on joint success. Replacing these counts with a global speedup would hide the hardest cases.

## Try to break the advantage

We chose eight tones because the previous test had three matched successes at this count. The [follow-up plan](detuning-plan.json) fixes ten new frequency layouts, a wider band, exactly ten starting sites and a shifted-resonance condition. Both regimes have two feasible networks constructed independently of search. The second case moves the centers away from the loaded frequencies by 0.40 to 0.49 percent. Both use Q = 40.

The phase proposal uses the identity Im Z / Re Z = Q(u/f − f/u) for one isolated parallel resonator with center u and test frequency f. Estimate u from that ratio. Use f itself when the imaginary error interval contains zero. Summed responses violate the isolation premise, so this is a heuristic. The checker still covers the full allowed continuum.

| Evidence | Initialization | Pairs / 10 | LPs | Median ms, all runs |
|---|---|---:|---:|---:|
| Broad | Geometric | 2 | 98 | 913 |
| Broad | Uniform | 4 | 96 | 865 |
| Broad | Workload | 10 | 20 | 33 |
| Broad | Phase | 10 | 20 | 32 |
| Shifted | Geometric | 0 | 459 | 1135 |
| Shifted | Uniform | 0 | 443 | 988 |
| Shifted | Workload | 5 | 237 | 625 |
| Shifted | Phase | 10 | 49 | 377 |

[All 80 receipts and measurements of CPU work](../results/detune/summary.json) are available. The phase method recovered all shifted pairs. It was 1.70× faster than the workload method on their five common shifted successes by median paired CPU ratio. The broad phase and workload methods have the same initial locations. Their timing difference is noise. There were too few matched successes to substantiate the predeclared 10× condition against either generic grid. We do not infer a reproducible tenfold gain.

The stress experiment is constructed around the frequency structure that the heuristics exploit. The shifted data use the same overall RLC family, with the alternative permitted center values hidden from the algorithm. Generalization to arbitrary source physics remains untested by this comparison. The other study of circuits outside the asserted class is in [the board panel](../results/boards/findings.md).

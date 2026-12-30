# When does a sensor have enough information?

The selected pilot is fixed. The two voltage-margin classes are as in [the pulse model](pulse.md). Here, change the experiment permission. A hypothetical monitor may observe every real time after the pilot at the same reported error bound, until a deadline. Waiting is its only cost. Compare this to a monitor limited to a clock, then to a clock with integer codes. The installed instrument, timing and uncertainty would have to justify any use of these calculations.

## Lower bound even with continuous information

For an interval of length Δ use a positive measure over retentions x between zero and one. At any positive real multiple t of Δ the atom is \(h_t(x)=(1-x^t)/(1-x)\). At zero retention its response is one, and at unit retention it is t. A fixed step therefore gives an increasing, concave drop curve on the positive time axis. If an alternative model has an underdamped or thermal feedback mode, this need not hold.

Fork searches for two finite positive networks with the same pilot interval and opposite attainable target margins. Call their intrinsic drops A and B. At all real times in the window they must differ by at most twice the telemetry error e. The pointwise midpoint is then a simultaneous common transcript. At the pilot itself supply the actual report. The two curves remain active even if a causal algorithm sees the entire past and queries again after any observed value. This is a lower bound in elapsed time with arbitrary sampling. It assumes the allowed errors include the constructed transcript.

A numerical grid cannot prove the continuum condition. Use a fine uniform grid only to construct a rational certificate. In cell i with relative position u in [0,1], concavity gives

\[
 A(i+u)\le (1-u)(2A_{i+1}-A_{i+2})+u A_{i+1},
 \qquad B(i+u)\ge(1-u)B_i+uB_{i+1}.
\]

The upper bound extends the **next** secant backwards. The lower bound interpolates the current chord. The difference of the bounds is affine in u. Check both endpoints with outward rounding, then swap A and B. That covers the uncountable interval. Knots are evaluated by the recurrence \(y_{k+1}=w+xy_k\) at the finer time unit. Both operations use directed integer arithmetic with a denominator of 10¹³. The extra support knot is evaluated on a model and never purchased as a reading.

## Upper bound from finitely many readings

On a proposed clock of r ticks per pilot period, change coordinates to retention over one tick. Each mode at tick k has a polynomial \(h_k\) of degree k − 1. Mass on that finer grid is at most the pilot upper bound H because \(h_r\ge1\). Conversely, reweighting a subinterval atom by \(h_r\) at the pilot recovers the same physical model. Nothing restricts the number of modes to those found in the lower-bound search.

A joint feasibility problem asks whether a P response and an F response can share every reading. It includes the two report-overlap constraints per tick. A strictly negative dual bound proves the joint problem empty. All polynomial inequalities are rechecked over [0,1]. The signed difference of the two overlap prices gives a vector w. Divide it by its absolute sum. The nonnegative prices on the remaining constraints give separate bounds

\[
 \sum_i w_i r_i\le U \text{ on P},\qquad
 \sum_i w_i r_i\ge L \text{ on F},\qquad U<L .
\]

The \(r_i\) are actual reported drops. To see the implication, collect the P and F terms of the dual separately and charge \(e\sum_i|w_i|\) to each. The dual already paid at least twice this amount because the sum of the two nonnegative overlap multipliers bounds the absolute value of their difference. This yields an executable signed readout. A score inside the open gap excludes both clear classes. It still cannot decide every zero-margin claim.

The pair search samples modes and verifies time continuously. The upper search samples times and verifies modes continuously. An unsuccessful search on either side leaves a bracket or an incomplete answer. Related work establishes quantitative extrapolation limits for [completely monotone functions](https://arxiv.org/abs/2401.15178), under different norms and data. Positive-measure recovery, conic infeasibility and output separation are established tools. The contribution evaluated here is the conversion into verifiable deadlines, physical defeating networks and deployable conditional readouts for a supplied pilot and error model.

## The constructed case

Use a 3770 mV reference and a 3430 mV pilot after 500 ms. The 8 s floor is 3200 mV, the two margins are 100 mV and the aggregate drop error is 5 mV. [Two explicit response curves](../results/stream/model.json) can supply the very same observations through **3101.5625 ms**. A signed filter at **1750 and 3125 ms** suffices. This brackets the earliest time to 23.4375 ms. It does not establish exact continuous-time optimality.

The [two ngspice transients](../results/stream/replay) give nominal endpoint voltages of 3295.00001 and 3104.99999 mV. They differ by approximately 190 mV. The 5 mV signed endpoint allowances reach the two clear classes. The largest sampled difference from analytical simulation was below 0.00008 mV. Inter-sample agreement is proved by the secant certificate, independently of that numerical comparison. These are normalized simulated circuits.

On a half-second clock, 3 s is too early even with all earlier readings. A filter using nominal 2 and 3.5 s works. A separate pair defeats using only 3.5 s. The [earliest-clock and count certificate](../results/clock/plans/model.json) and [integer readout](../results/integer/model/filter.h) can be checked independently.

## What the archive can support

The [prespecified counterfactual timing comparison](stream-plan.json) uses every pilot from the 5 mV cold study with two possible clear classes. The 55 inputs come from a single published Panasonic cell. Pilot selection is highly consequential. All 55 eventual readings were above 3200 mV, only 42 were outside the guard region and none were clearly failing.

- [Continuous monitor](../results/stream/summary.json). All 55 have a lower and upper bound. Median bracket width was 70.3125 ms, maximum 125 ms. The upper certificates used a median three taps. In 46 of the 47 cases with a sufficient single measurement, a stream filter finishes earlier. The respective median upper times on those 47 are 3.625 and 6 seconds. The other eight have a sufficient filter by 6 s. The stream is allowed more readings at more times.
- Half-second clock ([restore](../docs/reproduce.md#restore-the-archived-studies) `results/clock/score.json`). Every earliest tick and every minimum fixed sample count at that tick were proved. A continuous common response or a joint discrete pair excludes every earlier schedule. Separate feasible pairs defeat each smaller fixed set containing the final tick. This proves a count lower bound for fixed schedules. Adaptive count optimality above two readings is not asserted. Six cases required one sample, 44 required two and five required three. The median deadline is 4 s. In total 109 additional sample values were read.
- [Clock replay](clock-plan.json). This post-score experiment used original indexed rows with no interpolation. The largest absolute discrepancy between nominal and actual sample time was 13.002 ms. All 55 endpoints fell in the conditional intervals. The 42 clear passes produced no contradictory margin exclusion. Separate zero-margin interval proofs decided 45 correctly. This exercise has no failure sensitivity estimate and gives no population accuracy guarantee.

## Quantization changes the experiment

[Quantized input design](https://www.sciencedirect.com/science/article/abs/pii/S0005109812004177), [set membership with quantized measurements](https://arxiv.org/abs/2311.00611) and [branching certificates for integer programs](https://github.com/ambros-gleixner/VIPR) are prior work. The ADC comparison keeps the same pinned reference and pilot. It changes only post-pilot readout. Nominal codes are integers from 0 through 5000 at 1 mV per step. Saturation is excluded. A code c is possible at time t when the magnitude of the difference between c and the ideal voltage is at most 5.5 mV. Ties can round either way.

The first compiler tries signed dyadic coefficients with 0 through 30 fractional bits. For each coefficient it bounds the discrepancy at all four corners of the code and quantization-error rectangle. It checks the inequalities at the first integer past each decision boundary, together with a bound on every signed 64-bit partial sum. It does not infer infeasibility from a failed conversion. A search over ten spacings in the range 1 to 1000 µV certified all 55. At the coarsest spacing, only **34** original filters converted. [Individual contracts](../results/integer/summary.json) give the spacing found by this particular compiler.

The [replanning experiment](digital-plan.json) retained those 34, found nine alternative linear filters at the same deadline, proved nine delays and left three one-tick gaps. The [integer refinement](code-tree-plan.json) resolved all three. Two have concrete joint integer transcripts proving the additional wait. One admits a common *fractional* report but has no shared integer report. A tree with five leaves certifies its earlier decision. Each internal node splits the possible codes into two complementary integer intervals. Each leaf is an infeasibility proof on the corresponding relaxed box, converted to a signed readout. The original lower bounds are independently checked with actual integer codes.

[Final result](../results/code-tree/summary.json). **44 deadlines remained attainable, 11 required one additional half-second, and all 55 were priced exactly for the modeled ADC.** This refers to necessary elapsed time with arbitrary access to earlier clock ticks. It says nothing about the availability of the required error bound on a real device. The five-leaf case also admits a [shorter two-code score](score.md).

We compiled the C99 readouts on the local CPU at optimization levels 0 and 2. The first contracts, replanned contracts and decision tree were compared against exact expectations for 137,384, 136,425 and 2,640 input vectors respectively. These collections overlap. The [two-code reduction](../results/short/filter.h) additionally permits exhaustive enumeration. We made no embedded-hardware measurement, deadline benchmark or software qualification claim.

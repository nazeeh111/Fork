# Fork · Evidence transfer

**How much variation makes a shared test unreliable?** A laboratory can use a single measurement to qualify two identical devices. Even slight differences between copies can make that decision wrong. We give a sharp answer for a family of electrical loads with history-dependent loss and bounded measurement error.

![Both models fit the old evidence. Their predictions straddle the 17 mV limit and the new contrast intervals are disjoint.](../assets/replica.svg)

In a retrospective simulation, 29 previously verified workloads were challenged with an additional resistance of up to 50 mΩ. Identical responses within each of six networks required 35 further measurements. Allowing 2 mΩ of variation required 36. Without a transferable bound the same obligations required 87. Each measurement here is a contrast of three reset trajectories.

**The extra purchase has a witness.** Two constructed systems fit the previous data and the same 35 proposed reports. One exceeds 17 mV on a specified replica. The 36th measurement separates them. Fork exports both systems as executable numerical models and checks the measurement plan against the original profiles.

The user can also invert a budget. At 50 credits, how similar must the devices be? For this portfolio, the permissible difference is approximately 26.043 mΩ. The exact threshold is included with the calculation.

These are worst-case prices for a stated service requirement. Outcomes are simulated. No new hardware trial, external replication or general cost saving is claimed.

## 1  What can a measurement justify?

A software or hardware revision changes a device’s current schedule. An earlier verification supplies a frozen upper trajectory for the cold electrical response. At slot t, the current is I mA, the cold upper mean drop is v mV, and the allowed mean drop is B mV. With positive I, the remaining resistance allowance is b = (B − v) / I ohm. Fork checks the old qualification and the exact schedule before pricing any new measurement.

### The old order and its possible error

A history P is the list of earlier currents, with redundant leading rest removed. The device starts from the same state before each trial. For every permitted retention r, propagate a scalar state from zero. Here I₀ is the upper current of a calibrated linear band.

> Next state = r × previous state + max(0, I² − I₀²).
> P precedes Q when its final state is no larger at every allowed r.

This defines a preorder. Several distinct histories may give identical states. Let G be any nonnegative function preserving this order, with zero response inside the band. Let h be a repeatable residual function of the history. It vanishes inside the band and can otherwise take any value between zero and d. Total additional voltage drop equals I × R(P), where R = G + h. The permitted d is an engineering assumption, never estimated from a passing decision.

### Sharing between units

A job is assigned to a fixed replica before the input is applied. Jobs in one group have common clocks, definitions of stress and reset, and an asserted bound s on the difference in R between any two replicas at the same history. No constraint compares the future suffixes of their loads. Different groups never share evidence. We write c(i,j) for zero if i = j and s otherwise.

### The actual observation

Drive the prefix and final read together. Repeat the prefix with zero final current. Finally apply the read alone after the same duration at rest. Subtract the latter two final-slot means from the first. The cold response cancels under the stated model, leaving the read current times R. The error covers this entire difference, including drift, integration, offsets and timing. When only per-arm bounds are known, sum them and cover any additional errors. Exact holds, a reliable reset and measurement authorization require independent justification.

## 2  A sharp upper bound after any reports

Index a measurement by the job j and history Q. Divide the reported contrast plus or minus its absolute error by the positive read current. This gives an interval [l,u] in ohms. Include zero at rest for each job. Assume the same finite history set across the replicas, adding unmeasured entries where needed. An empty minimum means infinity.

For job i at history P compute two upper envelopes. W uses every history Q above P in the order. D uses only identical histories.

> W(i,P) = min of u(j,Q) + c(i,j) over measurements with P preceding Q.
> D(i,P) = min of u(j,P) + c(i,j) over measurements at P.
> U(i,P) = min of W(i,P) + d and D(i,P) on active histories.

On in-band histories set U to zero. **Theorem 1.** If some upper report is negative or some recorded lower endpoint exceeds U there, the record is inconsistent. Otherwise U is simultaneously attainable at finite entries. At unbounded entries arbitrarily large finite levels are attainable. These conclusions apply also to reports that contradict the original order.

### Proof

Any admissible G at P is at most the same replica’s R at Q whenever P precedes Q. Transfer to the measured replica costs at most c. Thus G is bounded by W. The direct constraints likewise give D. This proves necessity.

Both W and D obey the spread bound at a fixed prefix by the triangle inequality for c. Their pointwise minimum after adding d to W also obeys it. W preserves the history order and W ≤ D. Take G = W and h = U − W. All the required inequalities hold together. Cap infinite entries by applying the same sufficiently large truncation to W and U. This preserves order, spread and the residual bound. If transfer is disabled, compute the two envelopes independently for each device. The origin enforces the exact zero response. A continuous realization on arbitrary input histories is given in Section 4.

### Two distinct feasibility checks

An ordered reference has h = 0. Test the reference set with d = 0. A guarantee cannot be priced by serving an empty class. For a general response, include every target cap as a further upper observation to test existence of a simultaneous pass at the frozen cold contacts. An infeasible cap test is specific to these contacts. A more favorable cold circuit may still be possible.

For a sharp lower bound at P take the maximum of zero and all lower reports at preceding histories, less the transfer toll and, for distinct histories, d. Charging d even at identical histories gives an ordered component. Restoring the direct bounds adds at most d. Both satisfy spread. Each lower value fits its upper interval by feasibility. Thus the minimum is attained, and an excess at a frozen contact cannot be repaired by further consistent readings.

## 3  The price of serving every ordered reference

Every release must cover the enlarged family. The measurement plan must let every surviving ordered reference pass under all allowed measurement errors. The largest ordered reference W from Section 2 simultaneously fits every old reading when that class is nonempty. The targets here already had finite, sufficient bounds under their own order assumptions.

A target (i,P) is exposed if U(i,P) exceeds its cap b. A new measurement on job j uses the same history P. Write e for the whole contrast error divided by the read current. Define the test endpoint a(j,P) = W(j,P) + 2e.

> The test covers the target exactly when a(j,P) + c(i,j) ≤ b.

**Theorem 2.** At fixed posted prices, the minimum worst-case bill of any adaptive policy equals the least cost of a permitted collection covering every exposed target. If no such collection fits the access and count limits, an adaptive ordering cannot recover the guarantee.

### Proof

Any valid report on an ordered reference supplies a resistance upper bound at most a. Transfer then proves sufficiency. For necessity use W and answer every query at its upper error endpoint. Follow the unique path induced by these reports, fixing any random seed if success is required on every execution.

If an exposed target remains uncovered, choose v just above its cap and below or equal to U and all newly purchased bounds for that target. There are finitely many constraints, each strictly above the cap. Change only the response at that history. For every replica k set

> R(k,P) = max of W(k,P) and v − c(i,k).

The triangle inequality preserves spread. Since v ≤ W(i,P) + d, the increase on every replica is at most d. The old direct upper bounds and each new report still admit the changed value. Lower bounds remain satisfied. This opponent violates the chosen cap while producing precisely the reference transcript. No sound rule can release it and serve the reference on the same reports. Thus that path alone must pay for a cover.

The exactness concerns a guarantee on the ordered class. A realized response outside that class can yield a refusal even after every planned measurement. A reported cost is neither a success probability nor the expected cost on a population.

## 4  From a table to a physical counterexample

A finite comparison table is useful only if it extends to a response on actual input sequences. The following construction uses a finite bank of decays and a finite shift register. It is causal and continuous in the held currents at a fixed horizon. It establishes model admissibility under the stated abstractions. It supplies no claim about ease of fabrication.

### Extend the ordered component

For each pair of anchor histories with distinct ordered levels, find a retention where the higher level has strictly higher stress. Such a retention must exist, since otherwise the order would forbid the levels. Fork compares polynomials on the whole interval with exact signs. At a chosen separating retention make a continuous ramp, zero at and below the lower stress and one at and above the higher stress.

For a positive level take the minimum of its ramps against every lower site, then multiply by the level. Take the maximum over sites. At an anchor its own term reaches that value, larger terms vanish and smaller terms cannot exceed it. The origin forces zero in band. Repeat for each replica.

### Add the residual without looking ahead

Left-pad anchors with rest to the longest required width. Store the recent currents in a shift register. At each distinct active anchor add a tent of the required height. The value decreases linearly with maximum-coordinate distance to zero at a radius smaller than the distance to every other anchor and to the in-band cube. Take the maximum of the tents. At every listed history this recovers the prescribed residual.

### Enforce spread away from the data

For any vector z of replica responses at the same history, define T(z) at replica i as the minimum of z(j) + c(i,j) over j. This operation enforces the spread, fixes vectors already satisfying it and preserves inequalities. Apply T to the extrapolated ordered components and to the total responses. Because T commutes with a common scalar shift, the difference remains between zero and d. Both projections preserve the tables at listed histories. The executable can evaluate just the total projection. The other projection proves that a valid decomposition exists.

Under this model even a continuous response can hide an arbitrarily narrow departure. A bandwidth bound, a slope bound, a shared state equation or an instrument that exposes intermediate states would change the evidence problem.

## 5  The minimum price for one history

At one history each replica offers at most one unused read, with its own error and positive price. Sort the exposed caps. Among a sufficient collection choose a purchased test j with the smallest endpoint a. Every exposed job with cap below a + s must buy its own test, unless it is already j. No transfer from any other selected job can cover it. All larger caps are covered by j. This identifies a sufficient subcollection of every sufficient set.

Try each potential j. Reject a candidate if any mandatory self-test is unavailable or too imprecise. Use prefix sums of costs and missing-test counts, then binary search for the first cap at least a + s. With n jobs and one action per job this takes O(n log n) time and O(n) space once the history bounds are available. The stress-order calculation is separate.

### When counts couple the histories

Sum the independent prices if their selected tests fit each job’s remaining count. Otherwise enumerate the sufficient subcollections above, then keep the cheapest path for each vector of remaining counts after each history. This is exact by the same subcollection argument. The state space can grow exponentially in the number of binding quotas. The implementation returns unresolved at its search limit. An incomplete search never proves impossibility.

![Additional contrast count grows from 35 to 87 as variation between replicas increases.](../assets/pricecurve.svg)

For this figure d is 50 mΩ. The 35-contrast budget tolerates s up to 1.342820 mΩ after rounding down. A budget of 50 tolerates 26.042820 mΩ. At each exact threshold equality retains the cheaper result. The inverse is computed from rational breakpoints, without a numerical sweep.

## 6  Where the thirty-sixth measurement goes

Two simulated replicas in network C share a prefix of ten 25 mA holds, each 200 µs long. At the eleventh slot both draw 25 mA. The frozen cold upper mean is about 16.943929 mV. The resulting resistance allowance is 2.242820 mΩ. The largest ordered reference in this example is 0.3 mΩ at that history. A 10 mA test with 0.003 mV whole-contrast error can leave 0.9 mΩ compatible on the queried replica.

At 2 mΩ permitted variation, the other replica can reach 2.9 mΩ. A continuous construction uses additional loss of 0.6 mΩ on the queried replica and 2.6 mΩ on the second. A 6 µV report fits both versions of the queried replica. The command contains ten 25 mA holds before the 10 mA read. The contribution depends only on those earlier holds and a fixed replica label. The second replica can exhibit a mean drop of 17.016429 mV. Its direct contrast separates the scenarios.

![Five earlier matched contrasts cover both loads, while the eleventh slot requires one match per replica.](../assets/sharedpanel.svg)

### A seven-measurement replay

Isolating these two jobs gives a smaller test. Six hypothetical reports of 6 µV leave one slot exposed. With a seventh report of 6 µV, both upper means stay below 16.966430 mV. A hypothetical 25 µV report admits both outcomes in the broader class. At 26 µV even the lower resistance bound of 2.3 mΩ exceeds its 2.242820 mΩ allowance. Every consistent response at that cold contact exceeds 17 mV. The bound concerns the stated cold contacts. It cannot falsify every cold circuit.

All 35 proposed measurements concern the full set of 29 jobs. Each job has its own remaining acquisition count. The smaller replay uses a new, separate hypothetical budget. In the larger example the other network groups share their ordered responses within each group. On network C all 21 prior contrasts are checked against the two explicit responses. The 35 reports illustrate one optimal plan under exact sharing. The lower bound for every adaptive plan uses the common transcript in Section 3 at the specified spread. They were never acquired in a laboratory. Only the history resistances are assumed to transfer. No common cold circuit was inferred from the distinct workload qualifications.

## 7  Evidence, controls and reproducibility

The base study reopened 61 cold releases. After matched observations, 29 passed the ordered check. The table counts additional contrasts on those 29 jobs. Each row is a separate scenario. Prices exclude the earlier 68 matched contrasts and earlier calibration. A duplicate-only control merges identical requests on the same network. Full sharing also pools old observations within that network.

| Residual d, mΩ | Separate | Duplicates only | Exact sharing | Spread 2 mΩ | Spread 10 mΩ |
|:--|--:|--:|--:|--:|--:|
| 10 | 8 | 6 | 4 | 5 | 7 |
| 20 | 24 | 21 | 13 | 14 | 15 |
| 50 | 87 | 73 | 35 | 36 | 47 |
| 100 | 157 | 135 | 94 | 99 | 115 |
| Unlimited | 295 | 228 | 227 | 228 | 229 |

![Robustness of the individual workloads before sharing.](../assets/historymargin.svg)

A separate implementation checked 200 price jumps and all 90 tabulated combinations using 3,311 subset evaluations. The Lean proof checks the fixed-query equivalence on a finite replica list, the common transcript, the response lift and the mandatory self-test implication. The program, numerical simulation and adaptive path argument remain separate. The two-job replay and the independent curve check run locally from `extensions/order_prices`.

The study is retrospective. The 29 jobs reuse six simulated networks and adapted [OpenThread workloads](https://github.com/xaver-zak/openthread-sleepy-device-power-consumption/tree/a3daa2934e9096a821c4158ce92ae907c8236561/power_profiler_kit_II). The dependent tables and figures retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See also [data informativity](https://arxiv.org/abs/1908.00468), [multiple data sets](https://arxiv.org/abs/2002.01023), [order constraints](https://web.eecs.umich.edu/~qstout/abs/StrictIso.html) and [optimization certificates](https://arxiv.org/abs/2102.01977). The specific result here is a transfer price under explicit assumptions. Priority and general experimental superiority remain unestablished.

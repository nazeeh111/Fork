# How many histories must be repeated?

[Practical procedure](../docs/carryover.md) · [Cold and recovery model](carryover.md) · [Lean lemmas](../proofs/History.lean) · [Reproduction](../results/carryover/README.md)

The common scalar mixture in the [first recovery model](carryover.md) can be a poor description of a system with several interacting hidden states. In this problem a contrast holds a prefix exactly and reads at a fixed known current. We allow an unknown nonnegative resistance R on entire histories. The additional final-slot drop equals the read current times R. R vanishes when the prefix has stayed within the linear band. Identical zero-state repetitions must give the same response. This retains some physics and allows the effect of the past to be highly nonlinear.

## Two explicit alternatives

**Independent histories.** Apart from the zero band, an unknown function can assign arbitrary independent values to different exact prefixes. Ignore leading zeros in the resting state. This allows distinct histories with the same total charge or last current to have different losses. No prior on function values is used.

**Ordered histories.** Require $R(P)\le R(Q)$ whenever $p_P(r)\le p_Q(r)$ for every allowed retention. This is implied by an arbitrary bank of decaying states with a coordinatewise nondecreasing output. It is weaker than requiring one unknown monotone function of a particular weighted sum. The order can be checked by a single polynomial sign test. Both versions include the origin below all active histories.

These are separate physical assumptions. Choosing a smaller laboratory bill does not justify the order. Both retain the proportional response to present current and the same reset. They do not cover a history-dependent voltage offset at zero current, disturbance by the measurement, or the creation of a new state during the read that changes its own mean.

## Existence of an executable opponent

Let S consist of all target and measured prefixes and the origin. For each ordered pair write $i\preceq j$ if the hypothesis forces $R_i\le R_j$. For each retained observation store the resistance interval $[l_i,u_i]$. Use both bounds equal to zero at the origin. The smallest and largest values at a site x follow from

$$
L(x)=\max(\{0\}\cup\{l_i:i\preceq x\}),\qquad
U(x)=\min(\{+\infty\}\cup\{u_i:x\preceq i\}).
$$

Both envelopes are nondecreasing. Feasibility is equivalent to $L\le U$ everywhere. L itself suffices. Any unbounded entries in U can be replaced by a common finite constant above all finite data. For a target x with excess allowance $b_x=(B-v_x)/I_x$, if $U(x)>b_x$, lift L on the upper set of x to a value between $b_x$ and $U(x)$. This table is monotone, fits all previous observations, and the simultaneously attained cold response makes the target fail. Zero-current and in-band cases use the existing cold bound.

A finite table extends beyond the listed histories. In the independent case use exact matching and return zero by default. In the ordered case choose, for every required non-order $i\npreceq j$, one retention where the first polynomial is larger. This finite bank reproduces the entire order on S. For each higher table value $R_i$ and each lower value $R_j$, pick a separating coordinate. Make a continuous ramp on that coordinate from zero at j to one at i, clipped at both ends. Take the minimum over all lower j, multiply by $R_i$ and take the maximum over i. A site with no lower value can use its constant value. At a listed site k its own term is exact. Larger terms vanish and smaller terms cannot exceed the prescribed value. The origin ensures zero at reset. The extension is nonnegative and nondecreasing in each state. Thus an opponent need not assume a discontinuity or infinitely many internal states. The implementation stores the response table and order inputs, from which the separating retentions can be recovered.

## Exact worst-case count

A policy must serve every surviving reference whose extra resistance consumes at most a fraction f of the available voltage headroom at every target. All releases must cover every surviving response. Let

$$
V(i)=\min(U(i),\min_{j:i\preceq j} f b_j).
$$

The second minimum runs over targets. Check $L\le V$ first. If it fails there is no reference left. A zero-price claim based on an empty class would be misleading. An unconditional pass based on the original U is still legitimate.

A matched test at i reads $I R_i$ with error e. On the common transcript $I V(i)+e$ the highest compatible response is bounded at i by $V(i)+2e/I$. Every eligible test corresponds to a positive-current target so its V is finite. The table V, after truncating infinite entries elsewhere, is feasible and simultaneously realizes the entire script.

Delete targets already protected by U. Let the test at i cover a remaining j exactly when

$$
j\preceq i,\qquad V(i)+2e/I\le b_j.
$$

**Theorem.** The least number of matched tests guaranteeing reference service with universal soundness is the minimum set-cover cardinality for these sets.

For sufficiency, any report compatible with a reference supplies at least as strong an upper bound. For necessity, follow the common script. If an uncovered target j remains, its previous and all purchased upper bounds above j strictly exceed $b_j$. Lift the common reference on the upward set of j just enough to breach its allowance. The new response agrees with all observations, including repeated tests. The policy cannot satisfy both obligations at that leaf. Every adaptive strategy must therefore pay for some cover. The [formal argument](../proofs/History.lean) checks the lift and individual comparisons. The [checker](../fork/reassessment.py) verifies the chosen cover and a lower-bound proof. At each node pick an uncovered target. Any cover must buy some action covering it. Check the smaller bound after removing every target that action supplies, for every eligible choice. Reuse previously checked nodes. Empty action sets with a missing target are handled separately.

## When even favorable measurements cannot help

For some returns the common reference contract has ceased to apply. A different question is still answerable. Is there **any** continuation, consistent with all paid evidence, that could justify a release? This is a possibility question. It has no interpretation as success probability.

Suppose each matched history can be bought once in this stage. Remove purchased actions. Use the same cover calculation but replace $V(i)+2e/I$ by L(i). No valid report can put an upper bound below L(i). Conversely choose the single compatible function L and the reports $I L(i)-e$ for every new test. These attain the proposed upper bounds simultaneously. The minimum cover count is the **exact smallest number of additional tests on any successful continuation**. The pair of proofs combines a specific favorable schedule of reports with a lower bound on all shorter ones.

The verifier recomputes this price after every optional purchase. A real report can make the price increase or eliminate the possibility entirely. An operator must explicitly enable optional purchases, the total count limit remains fixed, and a failed acquisition is charged. A high observed lower bound above a target allowance preserves a failing cold witness under every consistent future matched return. Do not spend further on that decision. The optional policy does not promise to minimize the eventual expense on a particular realized device.

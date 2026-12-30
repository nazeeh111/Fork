# How much does an exact decision cost?

An agent can ask two different questions. One is whether every posterior that still crosses the limit will be narrow. The other is whether every possible unit can be labeled correctly. Only the second demands an answer arbitrarily close to the boundary. The cost of the first is returned by `verify`. The cost of the second is analyzed by `identify`.

## The exact-decision principle

Let X be the nonempty convex set of all feasible response vectors in a finite-dimensional space. No finite list of possible systems is required. The affine claim \(p(x)=p_0+c^\top x\le b\) has feasible witnesses on both **strict** sides. Action a costs \(k_a>0\) and returns \(L_a x\) with component-wise errors in a closed box centered at zero. All combinations of allowed errors are possible, including across actions. Write \(E_a\) for the rows with **zero** radius and \(V=\operatorname{span}(X-X)\). The menu is finite.

**Theorem.** The least worst-case cost of always answering the binary claim correctly by a deterministic adaptive policy is

\[
\min_{S}\left\{\sum_{a\in S} k_a:
  c\vert_V \in \operatorname{span}\{E_{a,j}\vert_V:a\in S\}\right\}.
\]

The minimum of the empty collection is infinity. This is also the least worst-case price of recovering the numerical value of p exactly. A fixed batch attains any finite optimum.

**Proof.** A spanning representation determines the linear part of p on V. Subtract an arbitrary known feasible reference, apply the linear representation to the exact reports, then add back its known value. This determines the numerical task and its sign relative to b. For the reverse direction choose an anchor \(x_0\) in the relative interior of X at \(p(x_0)=b\). Such a point exists. Mix a small amount of any relative-interior point with each strict witness and interpolate between the resulting two relative-interior points. Follow the policy under reports \(L_ax_0\). If the exact rows along this path do not span c on V, finite-dimensional linear algebra supplies \(v\in V\) annihilated by every exact row but \(c^\top v=1\). Both \(x_0\pm\epsilon v\) remain feasible for sufficiently small positive \(\epsilon\). Finitely many positive-radius rows admit the same reports on both worlds for small enough \(\epsilon\). The policy reaches the same leaf on opposite sides. This contradicts correctness. Repetition cannot defeat the center transcript. □

The same proof applies to arbitrary full-dimensional bounded report errors that contain a neighborhood of zero in their linear subspace after projecting out noiseless linear combinations. The implementation uses independent boxes only. A shared instrument bias can invalidate the box model. In particular, differencing two biased readings may give information not captured by declaring each independently uncertain.

**A local version for noisy designs.** If the same affine direction v is available both ways out to distance \(\rho\) at the anchor, any set of actions S leaves an opposing pair with gap at least
\(2\min(\rho,\min_{a,j} e_{aj}/|(L_a v)_j|)\)
when \(c^\top v=1\). Ignore zero denominators. The report at the anchor is admissible for both. This gives quantitative cuts even with entirely noisy channels. The two-world interpolation field in the exact checker specializes this argument to the line through the two endpoint networks.

## Computing the quotient without naming the true topology

For each block, responses to a unit of mass have rational components on a closed interval with positive denominators. Multiply by a common positive denominator and collect the vector coefficients of the resulting polynomial. On a nontrivial interval these vectors span exactly the possible generator span. Indeed a linear functional annihilates every value precisely when its scalar polynomial is identically zero. A singleton interval contributes just its response. Since every block has a positive capacity, independent nonnegative masses including zero generate a convex set whose affine hull is this linear span.

A feasible point strictly inside each evidence slab implies the restricted set has the same span of differences. Every other model vector can be mixed in by a sufficiently small amount. The checker tests the midpoint in **claim value** of the two witnesses at the threshold. Failure of this particular test does not imply dimension loss. In that case a lower bound uses the affine span of actual feasible networks and an upper bound uses polynomial identities on all generators plus the known exact evidence values. If the prices differ the result is an explicit bracket.

The checker computes a weighted hitting set on obstructions. Given a cheap candidate batch, exact Gaussian elimination either expresses c in its rows or returns a unit-change null direction. Every successful batch must include some exact channel that sees that direction. Add this cut and repeat. An empty cut proves impossibility. The result contains the actual rational directions, the tests seeing them, and any exact reconstruction coefficients. A finite search cap can leave the price unresolved.

This treats systems with the same value of p as equivalent for **reporting a result**. They need not be interchangeable for **predicting a future experiment**. A model reduction that merges systems on p alone can destroy available tests. The observations and the task must be retained together when planning.

## Relation to earlier results

The argument uses familiar linear estimability, relative interiors, and a fixed adversarial input. It is related to [generalized adaptive recovery with noisy information](https://doi.org/10.1016/j.jco.2018.12.001), [optimal recovery with observation errors](https://arxiv.org/abs/2004.00192) and [decision region determination](https://proceedings.mlr.press/v32/cicalese14.html). The particular target here is the worst-case cost of an exact *threshold* over a convex set that need not be symmetric, with heterogeneous costs and partially noiseless, bundled measurements. We supply a derivation and a cost-certificate implementation. We have not established priority. The result does not apply to disconnected model families, finite-shot statistical guarantees, average-case cost, or a decision task with a safety margin. The positive-resolution planner has a different proof.

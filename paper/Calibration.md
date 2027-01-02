# The price of sharing a calibration when the meter can jump

**Question.** Several devices were measured with one drifting instrument. An engineer can recover selected calibration records or pay to remeasure individual devices. How much evidence guarantees that a good batch can be cleared without accepting a bad one? What if the instrument changed state at an unknown time?

[Working example and input format](../extensions/bridge/README.md) · [Implementation](../extensions/bridge/engine.py) · [Formal scope](../extensions/bridge/Bridge.lean)

### Result in one example

Consider 25 sites, each reading 4.93 mΩ with residual error at most 0.01 mΩ. The specification is 5 mΩ. The unknown correction is bounded by 0.50 mΩ in magnitude, with at most 0.012 mΩ change per transition. A previously recorded independent midpoint standard can reveal the correction within 0.015 mΩ. Alternatively each site can be remeasured independently within 0.02 mΩ. Each observation costs one credit.

We require every intact batch with at least 0.20 mΩ headroom per device to be certifiable, under every allowed measurement error. Every release must protect against **all** compatible batches. The number of possible abrupt changes is an assumption about the alternatives, made before the next observation.

| Drift links that can silently fail | Least worst-case bill | Sufficient observation sites |
|---|---:|---|
| None | 1 | Midpoint standard |
| At most one | 3 | Devices 1, 13, 25 |
| At most two | 25 | All devices |

The midpoint correction is at most −0.12 mΩ on a guarded device. Its largest admissible report and the inverse measurement error together bound the correction there by −0.09 mΩ. Twelve steps later the site value is at most $4.94-0.09+12(0.012)=4.994$ mΩ. At drift 0.0125 this reaches exactly 5 mΩ. A midpoint **device** reading allows $4.80+0.04-4.92+12(0.012)+4.94=5.004$ mΩ at the ends. A single purchase at any other site has a still more distant end. Thus 0.0125 mΩ per transition is the sharp one-credit boundary, as long as all links hold.

With one break the two endpoints must each have local support since either can be isolated. Their two independent retests reach at most eleven transitions under this contract. The midpoint needs a third purchase. These three suffice because each interior site has support from both directions. Two breaks can isolate any site. With no data from that site the alternative can make it fail without changing any of the other readings.

This example is constructed. A 25-to-1 ratio here compares different physical assumptions. It is no estimate of a savings distribution or measured advantage over competing algorithms. A meter that drifts 0.017 mΩ per step can invalidate the one-credit result. For example, take correction −0.12 at site 13, increasing by 0.017 toward either end, and zero residual error. Both endpoints then reach 5.014 mΩ. Every initial reading and the low midpoint return still match.

## 1. A common adversarial transcript

Let $x_v$ be bounded real quantities. A directed edge $u → v$ of weight $c$ means $x_v ≤ x_u+c$. Two edges express an interval for a difference. Let $F$ be the nonempty set of feasible assignments. The claim is a finite conjunction of $x_i ≤ b_i$. The **service class** $G$ adds node upper bounds to $F$, is nonempty and implies the claim. We impose its bounds only when defining the class the procedure must serve. A decision on an actual return uses the full model.

An available action $j$ observes node $p_j$ to absolute error $e_j$ at posted positive integer cost $k_j$. The joint error set is the full product of intervals conditional on the state. A common additive offset can itself be a node. If actions supply additional channels or simultaneous constraints on the residual errors, the lower bound need not apply. The policy must pass every run on $G$ and may pass only when every compatible member of $F$ satisfies the claim. It may abstain otherwise. This asymmetric requirement distinguishes the cost of assuring a claim from the cost of identifying all parameters.

Let $V,W$ denote the coordinatewise greatest members of $F,G$ respectively. They exist because the feasible sets are compact and closed under coordinatewise maxima. Let $D(u,v)$ be shortest directed path length, including zero for the empty path and infinity for an absent path. Feasibility excludes negative cycles.

**Proposition.** A set of purchases $S$ suffices precisely when, for each target $i$,

$$
V_i ≤ b_i \quad\text{or}\quad
\exists j\in S:\ W_{p_j}+2e_j+D(p_j,i) ≤ b_i .
$$

The least cost of such a set is the least worst-case cost of any deterministic adaptive policy under this service requirement.

**Proof.** A report from a guarded reference cannot exceed $W_{p_j}+e_j$. A compatible alternative is constrained at the observed node by this quantity plus a second error. Propagating along paths proves sufficiency. Compute the actual posterior over $F$ and pass only if its greatest member satisfies the claim.

For necessity, fix the single response $W_{p_j}+e_j$ to every possible query, regardless of order. This is a valid run on $W$. For the purchases made so far, form

$$
X_v=\min\bigl(V_v,\min_{j\in S}(W_{p_j}+2e_j+D(p_j,v))\bigr).
$$

Each distance column as a function of destination satisfies all edge inequalities by path extension. Pointwise minima preserve those inequalities. Since $W$ satisfies every edge, $W ≤ X ≤ V$, so all original lower and upper bounds hold. At each paid node, $X$ lies between $W$ and $W+2e_j$. The fixed answers fit both worlds. This $X$ simultaneously attains every upper endpoint. If the displayed condition fails, $X$ violates a target. No sound policy can pass on that transcript yet. The policy must eventually pass on $W$, so its path alone must pay for a cover. Repetitions cannot reduce this bill. Conversely the fixed cover serves all required runs. □

The implication holds even if different failure scenarios have different edge sets, provided they all contain $W$ and the same healthy reference set. Use one obligation for each scenario and target, with that scenario's $V$ and $D$. The transcript remains fixed. Different scenarios may need different alternative assignments. This is essential when a broken link can lie on either side of the same site.

### What the software verifies

The primary solver propagates upper bounds and reweights each arc by $V_u-V_v$ to obtain nonnegative edge lengths. One truncated shortest-path search per action generates coverage. A weighted set cover selects the cheapest union of actions. This is a real combinatorial restriction. Any positive-cost set cover with coverable elements can be encoded using a node per set and element, all bounded by [0,2]. Constrain each element below each incident set node, require every element at most zero, and set all set-node guard caps to zero. Permit exact probes of the set nodes. Each probe covers precisely its elements.

The [ordinary graph checker](../extensions/bridge/check.py) validates extrema by tight paths to fixed bounds, recomputes individual probe effects with separate label propagation and checks a finite lower-price certificate. At any remaining set of obligations select an uncovered row. Every successful plan must buy an action supporting that row. The supplied lower label may not exceed that action's price plus the label of the residual obligations, for **every** supporting action. The empty set has label zero. Induction proves a lower bound. The checker adds back compulsory singleton purchases and compares the lower bound against an exhibited sufficient batch. No numerical tolerance enters acceptance.

The [Lean proof](../extensions/bridge/Bridge.lean) covers the response construction and the budget equivalence for deterministic well-founded decision trees on rational inputs, including repeated probes. It assumes certified greatest vectors and shortest paths. It does not verify the Python implementation. The argument above extends to real intervals. The implementation may decline a minimum when its resource limits are reached.

## 2. A drifting instrument with missing links

The CSV adapter associates site $i$ with a value $x_i$, correction $z_i$ and a report interval $a_i ≤ x_i-z_i ≤ b_i$. The bounds here concern a reading before correction. Denote the site specification by $C_i$. Neighboring corrections differ by at most $s$ unless a jump occurs. Removing at most $k$ links produces contiguous components. A component's only path between correction nodes costs $s$ times their separation. At the same device the empty path is available. These properties let us avoid enumerating all missing-link patterns.

For fixed purchases call a site a source for target $i$ if an original upper bound or a purchased bound there reaches $C_i$ along the intact path. Only sources in the target's surviving component can support the target. Every surviving component is an interval, and the number of missing edges needed to isolate it is the number of its boundaries interior to the chain.

* **Zero jumps.** Any source suffices.
* **One jump.** There must be a source on or to the left of $i$ and one on or to the right. Either end of the chain could be cut off just next to $i$. Conversely, one cut always leaves one full side intact.
* **Two or more jumps.** Only a source at $i$ is guaranteed to remain connected. Such a source suffices.

The [second formalization](../extensions/bridge/Cuts.lean) proves the path, interval and source reduction, with the source predicate as input. The [planner](../extensions/bridge/jumps.py) creates at most two obligations per site. This reduces the number of scenarios required for pricing. It does not change the worst-case complexity of general set cover.

### Returns outside the service class

On realized returns, the healthy explanation may already be impossible. Propagating each direction independently while ignoring how many links are broken could combine incompatible explanations. We instead project each site's interval onto the meter correction. For a current device interval $[L_i,H_i]$, intersect the original correction interval with $[L_i-b_i,H_i-a_i]$. Check every interval of consecutive rows for feasibility using a forward pass. At the next row, expand the previous possible correction by $s$ in each direction and intersect with the row's interval.

For each prefix and suffix compute the minimum number of feasible contiguous pieces needed to cover it. A feasible segment can contribute to a realized target bound precisely when the minimum numbers of pieces on its left and right sum to at most $k$. Within that segment intersect the forward and backward propagated correction intervals at the target. Each such value admits independent continuations to either end, so the resulting coordinate extrema are sharp. Take the union over compatible segments before reporting extrema. Repeating the partition calculation with every claim cap imposed tests the existence of a simultaneous pass. A joint failure may have no single site that fails in all assignments. The cost of the implementation is at most cubic in row count for one posterior, quadratic in storage.

### Inverting the budget

Let $[l_i,h_i]$ be the projected correction intervals on guarded sites. Without jumps in the service class, the first feasible drift is the maximum of zero and $(l_i-h_j)/|i-j|$ over distinct pairs, provided each local interval is feasible. Necessity follows from paths. Sufficiency follows by taking the minimum of all upper cones $h_j+s|i-j|$ at each site.

From that point onward both the guarded set and every alternative set expand with drift. The required price is nondecreasing. Each coverage threshold is closed on the affordable side. To see why an exact rational calculation is possible, multiply all fixed intercepts by their common denominator $D$. Each path bound is affine in $Ds$ with integer intercept and integer slope. A shortest path can be simple. A guarded endpoint followed by a transfer uses at most two such paths. With $n$ graph nodes, every finite coverage transition in $Ds$ has denominator at most $2n$. The feasible-service endpoint has this property too.

Two distinct rationals with bounded denominator $M$ differ by at least $1/M^2$. The [window algorithm](../extensions/bridge/window.py) uses exact bisection until the bracket is narrower, recovers the unique eligible boundary, then rechecks the price at equality and the stricter bill immediately above. It exhibits a counterexample against the old batch above the boundary. Checking twice the absolute correction radius suffices for the unbounded tail. These are sensitivity results. A procedure cannot establish the physical truth of a drift bound by discovering that a desired budget needs it.

## 3. Where the method failed to improve on a simple control

We tested a different use of the graph on [BIT-EIS](../data/bit/README.md). The input measurements are the published real parts of impedance at 21 frequencies between 100 Hz and 10 kHz. The eligibility, noise and release task are constructed. For each pair of frequencies take the minimum and maximum signed difference on 80 development sweeps. In 71 separate assessment sweeps, reveal only the two ends of the frequency range. Permit queries at odd indices, withhold all nine interior even indices for scoring and require all nine values at most 19.5 mΩ. Use 19.15 mΩ for the guarded class, 0.04 mΩ as the assumed absolute error, and one credit per paid reading.

| Width multiplier around each training midpoint | Outside at least one link | Pilot passes | Additional readings | Final passes | Forced failures | Undecided |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 57 | 1 | 58 | 4 | 9 |
| 1.25 | 2 | 50 | 5 | 55 | 4 | 12 |
| 0.50 | 70 | 32 | 0 | 32 | 2 | 37 |

The recorded targets met the criterion on 61 sweeps and failed on ten. Neither method issued a wrong pass or rejection on these outputs. **Evenly spaced readings matched all decision counts** at equal price and at equal realized spend. Each requested plan used one reading. No reading was bought without a sufficient affordable plan. At half width 34 pilots contradicted the model. A count of zero false passes can coexist with widespread model error.

This is a retrospective sensitivity study on recordings already used elsewhere in the project. The repeated sweeps are dependent. There was no prospective laboratory validation, new device measurement, blinded outcome custodian or measured meter drift. It would be incorrect to describe these empirical differences as guaranteed circuit laws. [Reproduction program](../extensions/bridge/archive.py)

### Other checks

A separate paired linear program compared every eligible fixed set on 120 generated graphs, 3,300 sets and 6,128 LP solves. It agreed on status, minimum price and sufficiency of the selected batch in all cases. Direct adaptive enumeration of 1,400 small integer games agreed, including 121 invalid reference classes. A separate check enumerated integer corrections and 1,902 purchase sets on 80 generated chains with unknown jumps. These finite tests complement the proof. [LP comparison](../extensions/bridge/compare.py) · [Adaptive enumeration](../extensions/bridge/games.py) · [Jump checks](../extensions/bridge/test_jumps.py)

### Relation to prior work

[Temporal constraint networks](https://www.sciencedirect.com/science/article/abs/pii/0004370291900066) already give the core distance machinery. [Optimal recovery with errors](https://arxiv.org/abs/2004.00192) and [bounded-error experiment design](https://www.sciencedirect.com/science/article/pii/0378475490900139) establish a much larger literature on worst-case information. [Noisy decision-class identification](https://arxiv.org/abs/1010.3091) studies a different objective under a probabilistic model. Meter offsets and controlled cancellation are standard experimental concerns, illustrated by the [Keithley measurement handbook](https://www.tek.com/en/documents/product-article/keithley-low-level-measurements-handbook---eighth-edition). The signed correction and drift bounds here are assumptions supplied by the lab, with separate residual bounds. The demonstration does not implement the handbook's current-reversal protocol.

The specific result investigated here is the alignment of a service class, an adverse class, an attainable transcript for every adaptive purchase order, and a compressed treatment of silent calibration jumps. No claim of priority or general superiority follows. Gain error, free side channels, topology changes beyond the stated omissions, shared setup costs, arbitrary nonlinear response and control-dependent sensor state require other models.

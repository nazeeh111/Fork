# The price of a threshold decision from a response prefix

Can two individually inconclusive readings settle a claim together? For a large class of response shapes the answer is no, even if the readings have different precision, prices and clock windows. One specific pair of responses explains why. Change the measurement operator or the shape assumption and the answer can change.

[Operating guide](../docs/shape.md) · [Verifier](../fork/shape_check.py) · [Sensors](../fork/instrument_check.py) · [Rational proofs](../proofs/Shape.lean) · [Shared faults](../proofs/Domains.lean)

## The claim and its domain

Measure an increasing loss $d$ after a step from rest. We assume $d(0)=0$, nondecreasing values and concavity up to the target time $N$. In words, the rise per unit time cannot increase. A positive sum of saturating exponential modes has these properties. They also allow arbitrary changes in slope and abrupt plateaus. No time constants, component count, or membership in a circuit library are required. A late knee, control intervention, nonuniform sample rate, or changed load can violate the contract.

History consists of closed boxes $l_i\le d(t_i)\le u_i$ with $0=t_0<t_1<\cdots<t_m<N$ and $l_0=u_0=0$. Errors are bounds. The observation at the target may differ independently from $d(N)$ by at most $\epsilon$. The engineering question is whether this **reported** loss is at most $B$. Its answer can differ from the separate planning question of distinguishing values at or below $B-G$ from those at or above $B+G$.

## 1. Two historical points are enough to prove an upper limit

For feasible history, the exact range of $d(N)$ is $[L,U]$, where

$$
L=\max_i l_i,\qquad
U=\min_{i<j}\frac{(N-t_i)u_j-(N-t_j)l_i}{t_j-t_i}.
$$

The lower end follows from monotonicity. For the upper end, the chord from $(t_i,l_i)$ to $(N,d(N))$ must lie below $u_j$ at $t_j$. These are all the restrictions. To see this, take the least concave nondecreasing majorant of the lower points. At a given time its height is the maximum of all past lower values and all lower chords spanning that time. For a construction, first replace the lower values by their running maxima. Form the upper hull by removing a middle point whenever its two successive slopes do not strictly decrease. Every surviving segment has nonnegative slope. A rising segment must begin at the first occurrence of its active level, and its right contact can likewise be taken at an original lower point. Flat pieces represent a previous maximum. Equivalently, maximize height over convex combinations of lower points whose mean time is at most the query time. An extreme combination uses a past point or two endpoints bracketing the query. This gives the same majorant and formula.

A history is feasible precisely when the majorant fits under every upper bound. Append any $z\in[L,U]$ as an exact observation at $N$. The old chord checks still hold. New ones amount to $z\le U$, and $z\ge L$ ensures monotonicity at the endpoint. The enlarged majorant is an attaining response. Extending it by a constant beyond $N$ preserves both shape conditions.

Consequently, a verified limit has a proof using at most two priced readings. A falsification needs at most one. Pick the least expensive proving pair or point, giving the origin zero cost. This is optimal among **all retained subsets** with additive nonnegative costs. Every sufficient subset inherits feasibility and contains a pair or point proving its conclusion. This statement does not refund any readings already bought. A passing report requires $U+\epsilon\le B$. A failure requires $L-\epsilon>B$. Equality belongs to the passing side.

### A sharp discrepancy certificate

An infeasible history has a two-point order conflict or a three-point chord conflict. To quantify how far outside the model it lies, widen each measured box by the same amount, keeping the origin exact. An order violation $l_i-u_j$ decreases at rate $1+\mathbf1_{i>0}$. A chord violation $(1-w)l_i+w l_k-u_j$ with $w=(t_j-t_i)/(t_k-t_i)$ decreases at rate $1+w+(1-w)\mathbf1_{i>0}$. The largest positive violation divided by its rate is exactly the smallest possible widening. The checker requires one tight contradiction and an explicit fitting path after that widening. A metrologist must justify any actual change to a tolerance.

## 2. A single opponent for every cheap sensor

Assume $G>\epsilon$, set $P=B-G+\epsilon$ and $F=B+G-\epsilon$, and suppose $L\le P<F\le U$. These adjusted values describe the two possible **latent** margin classes. A path can reach the good report margin if its endpoint is at most $P$. A path can reach the bad report margin if its endpoint is at least $F$.

**Theorem.** For independently bounded point sensors with monotone report envelopes, the minimum worst-case cost of a deterministic adaptive plan separating the two classes equals the price of the cheapest sensor that separates them by itself. If no such sensor is permitted, the same two feasible responses defeat every plan, even with unlimited repeats.

Define
$$
v=\min_i (F-l_i)/(N-t_i),\qquad D(t)=F-v(N-t).
$$

The line is nondecreasing and lies above every historic lower point, including zero. Pick a minimizing index $i$. Any failing curve is at least $D(t)$ between $t_i$ and $N$ by concavity. Taking the pointwise minimum of a feasible failing curve and $D$ preserves monotonicity, concavity, the origin and all past boxes. It gives a feasible failing curve $d_-$ equal to $D$ at **every** time after the history. Taking its minimum with $P$ yields a feasible passing curve $d_+$ since every historical lower value is at most $P$. The same construction works with the least majorant through the history and the failing endpoint.

A sensor can sample anywhere in a closed interval $[a,b]$ after the history and before $N$. At loss $x$ the report may be any valid value between nondecreasing functions $\operatorname{low}(x)$ and $\operatorname{high}(x)$, including its low endpoint. It separates every pair precisely when

$$
\operatorname{high}(P)<\operatorname{low}(D(a)).
$$

Sufficiency follows because even the earliest failing value exceeds the passing range after coding. Otherwise choose time $a$ and report the lower endpoint of $d_-(a)$. This is valid for $d_+$ too, either because the curves coincide or because the upper report at $P$ reaches this value. All inadequate sensors can return these replies simultaneously. No amount of branching helps on that transcript. With additive nonnegative prices a plan cheaper than every separating sensor has only inadequate sensors on its path. The single separating observation gives the matching upper bound.

For a common analog error $e$, strict separation at $t$ is equivalent to $D(t)>P+2e$. If $F>P+2e$, it first becomes possible strictly after

$$
\min_i\left[t_i+(P+2e-l_i)(N-t_i)/(F-l_i)\right].
$$

When $F\le P+2e$ every allowed analog read can overlap. Equality permits a common report. The uniform implementation additionally checks an explicit opposing pair over the entire cheaper time prefix. The mixed instrument checker works on individual channels and can price heterogeneous errors, early sampling and quantizers.

The theorem separates two extremes. A subsequent report may exclude one or both margins and leave $B$ undecided. Under average loss, a cheap inconclusive read that often suffices can beat the minimax policy. The [transfer study](../results/arts/README.md) tests that different objective.

## 3. A price with faulty measurement paths

Group channels by a shared cause of failure. Allow at most $k$ groups to replace any of their readings arbitrarily, including dropping them, and up to $u$ additional groups to erase readings. The historical record is trusted. Call a group informative if it has a permitted separating channel. Use the cheapest such channel in each group.

**Corollary.** The minimum worst-case cost is the sum of the smallest $2k+u+1$ such prices. Fewer informative groups imply impossibility.

For sufficiency, use those groups once each. Two opposite explanations of a common report can jointly declare at most $2k$ groups faulty. Of the remainder, at most $u$ can be silent, since a genuine observed value cannot equal an erasure. At least one group would have to return a genuine value possible on both sides. Its separating channel forbids that.

For necessity, run any adaptive policy against the fixed pair above. Inadequate channels always admit a common honest value except in an already silenced group, which can remain silent. On first use of an informative channel from a new group assign the first $u$ groups to silence, the next $k$ to honest answers from the passing curve, and the next $k$ to honest answers from the failing curve. Keep each assignment on later uses. Until a further group is queried, one world can call the failing answers faulty and the other can call the passing answers faulty. Both retain the whole transcript, including earlier honest common replies. Thus the strategy must pay for the stated number of distinct informative groups. The lower bound allows individual omissions within an erasure group, so it can drop the first informative reading even after an honest reply to an inadequate one.

**Counterexample to a broader reading.** Suppose instead that one of two channels may be permanently offline and no other fault is possible. Each offers a separating reading for 10 credits. The first channel can also return a heartbeat for one credit before both measurements. The heartbeat by itself says nothing about the loss. If it arrives, buy the first channel. If it fails, buy the second. This adaptive plan costs 11 credits against the 20 required when a channel may erase just the informative reading. The distinction affects the experiment itself.

The [Lean domain proof](../proofs/Domains.lean) formalizes the group obstruction and sufficient batch bound under explicit report premises. [Shape.lean](../proofs/Shape.lean) proves capping, affine trimming, a tangent construction and one-read optimality over rational times and values. The real-variable statements here use the same elementary inequalities. Neither file verifies the C implementation, the archive assumptions, or sensor calibration.

## 4. Exact streaming on a small processor

The [C99 implementation](../integrations/fork_shape.h) maintains the largest lower value and the tightest future upper ray. It also retains a deque of upper-hull contacts of the historical lower values starting at the active lower contact of that ray. At the first sample the upper ray goes from the origin to the observed upper point. On a new sample at time $t$ the following invariants suffice.

1. A high endpoint below the old lower maximum contradicts order. A low endpoint above the current extrapolated ray contradicts the active chord. Otherwise the old sharp interval intersects the box, proving feasibility.
2. A new upper observation above the ray cannot tighten any future bound. Every candidate ray through that observation and an earlier lower starts at or above the old ray at time $t$ and has at least its slope. This uses the fact that the old ray, extended backward, lies above every earlier lower.
3. If the new upper is lower, the new active ray has the smallest slope from any past lower to that upper. It begins below the old ray at $t$, has smaller slope and lies above every past lower. The old active contact dominates every earlier candidate for this shallower tangent. Walk the front of the deque while the next contact lies above the candidate ray. Decreasing hull slopes make this walk sufficient. Points discarded from the front cannot become active later.
4. Lower values no higher than the current peak cannot control a future nonnegative tangent. For a higher new lower value, remove dominated contacts from the back to restore decreasing slopes and append it. Each contact enters once and leaves at most once, giving amortized constant update time and linear worst-case storage.

The horizon, signed magnitude, radii and limit are bounded by $10^7$ in input units. Sums and differences fit in signed 32 bits. Products of time and loss, including the final cross-products, fit in signed 64 bits. This argument assumes the compiled capacity bounds, initialized state, ordered inputs and no external memory corruption. Exhaustion, invalid arguments and contradiction are terminal states. Only the three ordinary decision states carry usable bounds.

## Literature and limits

Linear-time special cases in shape fitting precede this work. See [Durfee, Gao, Rao and Wild](https://arxiv.org/abs/1905.02149). Statistical intervals for shape-constrained regression have different coverage semantics, as in [Cai, Low and Xia](https://arxiv.org/abs/1305.5673). Adaptive information on nonsymmetric convex classes is a long-standing subject in [optimal recovery](https://doi.org/10.1006/jath.1995.1071). The error-correction principle for corrupted sensors is established, including [Fawzi, Tabuada and Diggavi](https://arxiv.org/abs/1205.5073). We make no priority claim for fitting, the coding threshold or adaptive transcript arguments. The result of interest here is the explicit shared pair that reduces a **priced claim** to individual channel checks, with a verifiable counterexample when the budget is insufficient.

These conclusions rely on marginal box errors, arbitrary simultaneous allowed report choices, noninteracting observations, no bundled prices and no extra structure coupling the sensors. Window averages, correlated calibration offsets and strictly positive relaxation spectra can invalidate the capping argument. A resistance drift measurement that resets the process requires a different model.

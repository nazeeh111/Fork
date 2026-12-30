# What can a collection of imperfect meters guarantee?

[Run the example](../docs/meters.md) · [Policy and error lemmas](../proofs/Reset.lean) · [Independent checker](../fork/portfolio.py) · [All six simulated networks](../results/reset/README.md)

A designer knows that a supply responds linearly up to a current C. Above C an unknown extra drop may appear. A laboratory offers several ranges, meters of different precision and independent reset trials. Testing at higher current may involve paying for a less accurate sensor. Which purchases suffice, and can a cheaper sequence succeed by choosing each next test after seeing the last reading?

This is a decision problem about a **revised design**. A strategy that refuses every design costs nothing. Require the strategy to serve every compatible linear reference for every allowed measurement error. Whenever it does serve a load it must provide a schedule valid for every compatible member of the enlarged family. A schedule must move no work earlier, meet each deadline and the completion date, and preserve all charge. The upper voltage limit applies through the tail. [Definitions and the exact-readback theorem](calibration.md) give the scheduling model.

## 1. Assumptions

Take a zero-state stationary passive linear core with causal impulse coefficients $h_j$ in ohms. Slot currents in mA are held. Drops are **slot means** in mV. Compatible cores have an attainable common componentwise upper response $h^+$ through the horizon. Let $H=h^+_0>0$. For checking later measurements we also certify an attainable lower first coefficient $L$. The coefficients beyond zero may have either sign. The schedules use nonnegative increments on a fixed grid of size $q$ and have a peak P.

The unknown added series drop $\phi(x)$ is zero up to C, convex and nondecreasing on the positive axis, with no finite bound on its later slope. Its odd extension is dissipative. This class excludes a dynamic foldback or changing operating point in the series term. All earlier inputs are inside the linear band. We require an independent reason for those restrictions.

Each allowed offer $i$ is a positive one-slot command $a_i$ from reset. Delivery $s$ lies within $\delta_i$ of the command. Current readback $r$ lies within $\eta_i$ of delivery. The measured voltage $y$ is within $e_i$ of $h_0s+\phi(s)$. The lab can enforce these bounds without having to assume a successful experiment. Acquisition credits are positive and additive. There is also a hard slot limit, with the same reset charge per offer. Errors are adversarial and simultaneous. They need not average out. The theorem does not cover multistep drives within one reset or ancillary observations of the internal state.

## 2. A single transcript prices every subset

Define the guaranteed exposure $b_i=a_i-\delta_i$, the maximum hidden delivery difference $D_i=2\min(\delta_i,\eta_i)$ and an excess voltage cap

$$
E_i=2e_i+H D_i.
$$

A test with $b_i\le C$ can always be answered inside the known band. It supplies no compulsory extension. Consider a subset S of the remaining tests. Place points $(0,0)$, $(C,HC)$ and $(b_i,Hb_i+E_i)$ for $i\in S$. Join the **lower convex hull** up to the last abscissa $T=\max(\{C\}\cup\{b_i:i\in S\})$. Denote its piecewise linear total response by $g_S$. It has slope H through C and slopes at least H thereafter. Every convex function bounded by the points is bounded by their lower hull. This follows by interpolating any two upper bounds and taking the least chord, including single-point equalities.

**Claim.** S can guarantee the two obligations precisely when some permitted grid schedule x satisfies

$$
x_t\le T,\qquad
g_S(x_t)+\sum_{j<t}h^+_{t-j}x_j\le B
$$

at every slot t. B is the declared ceiling. Moreover the minimum such portfolio cost is the minimum **worst-case** cost of any adaptive strategy drawn from that list, under the same slot cap. The optimum for an empty feasible family is infinite. For an empty list the condition is simply feasibility through C.

### Upper bound

Let the observed transcript be consistent with a linear reference. For offer i let its delivered current in that reference be $s'$, and in a compatible alternative be $s$. Both must fit the very same readback and commanded interval, so $s'\le s+D_i$. With $g(x)=h_0x+\phi(x)$,

$$
g(s)\le y+e_i\le Hs'+2e_i\le Hs+E_i.
$$

Also $g(C)\le HC$. Since $C<b_i\le s$, interpolation yields $g(b_i)\le Hb_i+E_i$. Every lag contribution is bounded by its upper counterpart on nonnegative scheduled currents. Consequently the displayed schedule serves all compatible machines on every linear-compatible branch. A strategy may stop on the other branches. The implementation can additionally serve certain nonlinear branches by testing their realized response bounds.

### Lower bound against a branching strategy

Choose the **same** $h^+$ core with zero excess for a reference throughout. For each query return

$$
r_i=b_i+D_i/2,\qquad y_i=H(b_i+D_i)+e_i .
$$

These reports are valid at reference delivery $b_i+D_i$. The entire interval $[b_i,b_i+D_i]$ fits both the commanded and current-readback boxes. Follow this script to a leaf of any candidate strategy. It must supply some schedule since the reference remains possible. Let S be the distinct offers on that branch. Repeated queries may receive the same response.

Take the alternative with the same linear core and total instantaneous curve $g_S$. At $b_i$ its response is at most $y_i+e_i$. At $b_i+D_i$ it is at least $y_i-e_i$. Continuity gives **some** delivery in that interval producing an admissible voltage. This qualification matters when one instrument's cap lies strictly above a chord from two others. Always using the lowest delivery can give an invalid witness. The implementation [constructs the second delivery explicitly](../fork/meter.py) by inverting the affine faces.

Extend the last face with slope at least its current slope, and sufficiently large to exceed $B+P\sum_{h^+_k<0}|h^+_k|$ at the first scheduling grid value above T. Thus even negative earlier contributions cannot rescue a larger current. The construction retains continuity and the same common script. A lower-peak query omitted earlier can take identical deliveries in the known band.

The reference transcript is independent of S. The **alternative** can depend on S, which is enough to refute a universal claim at that leaf. For every cheaper branch a failed superset also suffices, since its common reports remain valid on any subset. The distinct offer cost and slot use are no greater than those of the path. Hence an adaptive policy cannot reduce the worst-case bill below the cheapest feasible subset. Early stopping can still reduce realized cost. The deterministic proof applies to randomized choices required to be valid on every path.

### What the checker does

The [search](../fork/portfolio_search.py) considers at most twelve offers. It first tries the union. On failure it may cover all affordable subsets by one certificate. Otherwise it considers sets in increasing price order and extends failed sets to cover more alternatives. A positive result supplies a schedule whose voltages are checked directly. A separate [replay](../fork/portfolio.py) verifies the downward cover of all cheaper sets. No search status or numerical solver is accepted as an infeasibility argument.

When $h^+$ is nonnegative and nonincreasing, the affine faces of $g_S(x)-Hx$ have nonnegative slopes. The [prefix argument](calibration.md#3-compute-the-minimum-without-enumerating-schedules) applies to every face. A missed deadline is witnessed by simultaneous prefix bounds. When the impulse rings, require every face inequality in the [cumulative integer program](../fork/calendar.py). Its checker accepts only exact bound deductions and integer branch covers. A numerical search can fail to find such a proof.

The [Lean file](../proofs/Reset.lean) formalizes the common branch with two resource limits, a sufficient transfer condition for a fixed batch, and scalar inequalities for bounding a hidden delivery and fitting a common report. The chord geometry, physical realization, integer search implementation and bridge from these electrical assumptions to policy transfer are mathematical arguments and executable tests outside those lemmas.

## 3. Interpreting a return

Intersect the two delivery intervals for each actual reading. Write $[l_i,u_i]$ for the intersection and $[v_i,w_i]$ for the reported voltage interval. For a continuous nondecreasing response g, one delivery fits both exactly when

$$
g(l_i)\le w_i,\qquad g(u_i)\ge v_i .
$$

Set $\alpha=\min(\{H\}\cup\{w_i/l_i\})$. If $\alpha<L$ the reports conflict with the family. Otherwise take the lower convex hull of $(0,0)$, $(C,\alpha C)$ and $(l_i,w_i)$. This is the greatest possible total response through the largest observed lower delivery. Every upper cap is above or on the line of slope $\alpha$. The resulting first slope is exactly $\alpha$. Beyond the last point take a continued slope large enough for all remaining lower constraints. If this curve misses any lower constraint inside the measured domain, no compatible response exists.

All first gains between L and H are attainable by mixing their compatible cores. For histories with uncertain impulse amplitude, use the same convex mixture on **reciprocal** amplitudes. Each observed interval imposes two linear inequalities in the moments and the reciprocal amplitude. The convex projection is therefore still valid. A generic per-slot uncertain history supplies only nominal-current witnesses and outer inequalities. An exact price requires the contacts to be attained in the verified set.

When $\alpha=H$ the common upper core attains the entire curve and its lag contributions. Otherwise the code conservatively takes the maximum of that curve and $Hx$, retaining each crossing and every earlier upper lag. This outer bound permits a sound release. A failure of that relaxation alone earns no counterexample. In the ordered case the checker recomputes a feasible schedule or verifies a deadline failure. For a signed response a post-test counterexample applies to the specific proposed revision. Other schedules may remain open.

## 4. Complementarity and its limits

The two-slot [example](../examples/dual-range) requires five integral units of work. The history admits the simultaneous upper response $(1,0.5)$ and a lower first coefficient 0.96. The 3.6 mV ceiling forces the schedule $(3,2)$ on that upper core. A smaller first slot would leave at least three units for the second and exceed its limit. Here $C=1$. The low-range instrument costs one credit and caps the additional drop at 2 mA by 0.08 mV. The wider instrument costs two and caps the additional drop at 3 mA by 0.58 mV.

The first meter leaves the 3 mA slot unprotected. The second alone permits 0.29 mV extra on the 2 mA slot, which has only 0.1 mV of slack. Together both slots have worst-case 3.58 mV. A single reference test costs nine credits. Thus three credits are necessary and sufficient, including against adaptive choices. The two meters are strictly complementary. The first alone and the second alone each have zero gain on this Boolean decision. Ordinary greedy coverage guarantees based on diminishing returns need separate hypotheses.

In the [six-rail study](../results/reset/README.md), the cheapest sufficient single test tied the portfolio planner on all 96 costs or refusals. Complementarity was absent from those optima. This negative result argues for reporting both exact single-test and multistep controls. The example is a possibility proof, not a prevalence estimate.

## 5. What can a change in latency buy?

For a fixed completion slot and charge, increasing the delay allowance preserves every previously legal schedule. The optimal cost is therefore nonincreasing. If two delays have the same certified minimum, the whole interval has that minimum. The [trade-off checker](../fork/tradeoffs.py) requires both endpoint proofs, checks the complete interval cover and refuses a missing price transition.

For a failed job it also asks if even the upper linear core with no hidden loss can be scheduled at the allowed peak. If that fails, a better measurement cannot supply a universal guarantee. If it succeeds, it tests a hypothetical perfect instrument through the greatest guaranteed exposure of the permitted offers. A failure there admits the reference and a loss that rises only beyond that exposure. A success there and failure of the actual menu isolates the effect of available precision and combinations. These diagnostics change assumptions only for comparison. They issue no measurement or delay change.

## Context and attribution

[Optimal recovery with bounded errors](https://arxiv.org/abs/2004.00192), [nonlinear set membership](https://www.sciencedirect.com/science/article/pii/S0005109804000470), convex interpolation, matrix moment tests, and common-transcript arguments have a long history. [Adaptive submodularity](https://arxiv.org/abs/1003.3967) studies different guarantees under explicit diminishing-returns hypotheses. The contribution investigated here is this particular equality of experimental and adaptive cost for an obligatory reference class with flexible scheduling, reset-specific readback uncertainty and open convex continuations. No priority determination is claimed.

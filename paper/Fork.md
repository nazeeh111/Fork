# Fork
### What is the least evidence a design needs?

An engineering agent proposes a 54 mA burst. A fixture has observed the port only through 10 mA. Can the work be moved, without losing charge, so that one smaller measurement is enough to justify the revised load? How small could that test possibly be?

![Charge-preserving revision and two responses](../assets/burst.svg)

**Abstract.** We study the cost of establishing an electrical claim when the design can change. A policy must remain sound after adding an unknown convex series drop and must qualify a feasible schedule for every compatible linear reference. Under an attainable common impulse ceiling we derive the minimum required test amplitude. One reset reading suffices. Two passive systems defeat every adaptive policy of smaller peak. A synthetic case needs a 15.1 mA command, with a proof of the deadline missed below it.

With imperfect current readback, a common response to every instrument makes the least worst-case adaptive cost equal the least sufficient batch cost under a reset contract. Two complementary tests can beat every single purchase. In 96 simulations the best informed single-test rule nevertheless tied the portfolio method. With delayed resistance, 27 earlier approvals fail in simulation. Replaying selected histories recovers 23 withheld passes in 112 additional contrasts. Checking histories separately used 342 on the same cases.

**Evidence status.** This is a local computational study. The voltage tests above are simulated. Published recordings also support separate retrospective tasks. No new hardware measurements, external replication, adoption or general performance advantage are claimed.

## 1  A decision worth buying

Generating another circuit or scheduling another burst is cheap enough to do repeatedly. Establishing that the next proposal is justified by yesterday’s evidence is a different problem. A simulation can be entirely correct about its own equations while an omitted component changes the answer.

### Two obligations for a verifier

A policy that refuses every proposal needs no instrument. A policy that must accept every proposal cannot be sound when a real violation is possible. We therefore distinguish a **reference class** that must receive a useful answer from an **enlarged class** on which any release must be justified. The reference in the main example consists of the linear ports compatible with the pilot. The enlarged class may also contain an invisible series element. The decision includes a choice of revised schedule.

For every compatible reference and every allowed error, require a passing schedule by the deadline. For every compatible member of the enlarged class, require that any issued schedule really respect the ceiling. A refusal is allowed on an unexpected reading. The two requirements force an informative test without relying on a probability distribution over the missing physics.

### What is minimized?

The primary resource here is the largest commanded current. Prior work examines fixed-network worst-case droop, scheduling and optimal recovery [33]. An expensive fixture may be needed to cross even a small additional range. Among probes of sufficient range, the theorem uses one slot after reset. A separate problem counts acquisition time when the peak is fixed. Frequency experiments use user-supplied prices. These costs have distinct meanings and are never added into one score.

The hardest part of a counterexample is making it admissible. We require actual circuits or explicit response curves behind each impossibility claim. An optimization failure stays unresolved. A numerical approximation can propose a schedule, an inequality or a pair of networks. The verifier checks those objects against the input history and the claim.

Sections 2–10 treat current range and transient evidence. Sections 11–16 price imperfect instruments. Sections 17–33 examine hidden source dynamics. Sections 34–44 study acquisition policies. Sections 45–48 treat electrical work. Sections 49–59 reopen fixed schedules after admitting recovery dynamics.

## 2  What a finite voltage history constrains

Let x_j denote the incremental current in mA held during slot j, of duration T ns. Let v_j be the mean incremental voltage drop in mV over the same slot, measured at the same port. Every acquisition starts at the same zero state. We assume a causal stationary linear relation and nonnegative input work for every finite drive. Slot means must be well defined. A nonlinear operating point, active regulation, a hidden initial charge or an unresolved switching edge can break this contract.

> v_j = Σ from i = 0 to j of h_(j-i) x_i
> Work in pJ = T Σ x_j v_j / 1000.

The symmetric part of this triangular convolution is Toeplitz, with first row h_0, h_1/2, h_2/2 and so on. Nonnegative work makes every section positive semidefinite. The classical trigonometric moment representation [26] gives a finite nonnegative measure μ on the interval from −1 to 1. With T_k(cos θ) = cos(kθ),

> h_0 = ∫ dμ,      h_k = 2 ∫ T_k(c) dμ(c)   for k positive.

Conversely the work is the integral of the squared Fourier magnitude of the drive, with the unit conversion above. We impose no bound on the number of modes. Convexity gives a finite representation for each finite section. After normalization, n moments lie in the convex hull of a curve of affine dimension at most n − 1, so n atoms suffice.

### A physical witness at every frequency

For mass a at c, set θ = arccos c and ω = θ / T in SI units. A parallel LC circuit has impedance impulse response cos(ωt) / C. Choose C = T sinc²(θ/2) / (2a) and L = 1 / (Cω²), where sinc u = sin(u)/u. At zero frequency use just the capacitor. Integrating over two rectangular slots gives the squared sinc factor. For the same slot, causality halves the square integral. Adding such ports in series realizes the moments. Ideal component accessibility is a separate laboratory question.

A finite density test is sufficient but can reject a positive moment sequence. The alternate exact Toeplitz completion [35] uses rational prediction residuals. Extend the shift on the Gram vectors by an orthogonal map. Its symmetric part has a spectral measure that realizes all the required cosine moments. This also gives a circuit export for long-lived modes.

## 3  From a search grid to a continuous proof

Every voltage observation imposes two linear inequalities on μ. A peak claim involves one linear functional per time. Input work is itself a linear functional of μ once the current is fixed. Both types of claims therefore admit short upper certificates.

For inequalities ∫ a_i dμ ≤ b_i, nonnegative weights w_i and mass cap H, an upper bound on ∫ r dμ is

> Σ w_i b_i + H max(0, sup over c of [r(c) − Σ w_i a_i(c)]).

The proof integrates the residual polynomial against a nonnegative measure. The supremum is over the **entire** interval. The search uses sampled frequencies. The verifier substitutes c = 2t − 1, expands each Chebyshev term using the real part of a complex binomial, then raises all terms to a common Bernstein degree. The basis is nonnegative and sums to one. The largest normalized coefficient is a valid upper bound. Midpoint subdivision uses integer arithmetic. A resource limit may leave slack but cannot promote a sampled bound to a proof.

### What sets the mass cap?

An isolated initial current x with uncertainty η and observed voltage y with radius e yields H = (|y| + e) / (|x| − η) when the denominator is positive. More generally subtract twice the sum of the prior current magnitudes and account for every uncertain slot. This uses |h_k| ≤ 2h_0. At index j starting at zero, inflate the voltage box by (2j + 1)Hη. The inflation is conservative. A general witness must fit at nominal currents. The bounded impulse variant checks a single shared delivered amplitude.

For a lower bound on the smallest possible peak, choose a convex combination of the time functionals and upper-bound its negative. For the opposite extreme, bound each reading separately. A compatible network is required before either binary verdict. The checker also reports the distance from the outer endpoints to the actual networks found. A contradiction certificate uses a strictly negative bound on the integral of zero. A solver failure cannot substitute for this inequality.

## 4  Opposing networks and the next capture

![Two competing passive voltage responses](../assets/chambers.svg)

The example observes a 10 mA slot followed by zero current. Reports of 5 and 1 mV have radius 0.05 mV. With no circuit order fixed, two feasible networks give peaks near 5.48 and 70.35 mV on a different twelve-slot load. Each value is within 0.00011 mV of the corresponding outer bound. The estimated interval depends on controlled, held currents.

### When a single linear quantity is protected

Project the clear passing and failing sets onto their first k impulse coefficients. For exact delivery, both are compact convex sets under a mass bound. Write D for the differences between the failing and passing projections. Let A be the symmetric command ceiling and e the readout radius. For nonempty projections one final reading after k slots separates the classes precisely when

> A min over d in D of Σ |d_i| > 2e.

A minimizing pair below or at this threshold admits common midpoint replies on all slots of every such drive. Conversely convex minimax interchanges the minimum over d and the maximum over commands of their dot product. The box support gives the expression above. Reverse the maximizing command to separate the classes at the final reading. For the peak over many slots the failure set is a union. A proof must address every remaining time. The example above uses six slots and a two-slot reset to separate 7 from 33 mV. It does not necessarily decide 20 mV.

## 5  The design can move

Take a nonnegative workload. One unit requires current q for one slot and consumes qT pC. Units arriving at i can move to any slot from i to i + d, subject to a final completion slot J. They cannot start early. The observed horizon can extend past J to include recovery. Assume that moving a unit preserves its charge demand and that the port dynamics do not depend on the schedule.

Let S_j be cumulative executed units, A_j cumulative arrivals, with earlier indices zero. A schedule is possible exactly when S is nondecreasing, A_(j-d) ≤ S_j ≤ A_j, and S_J = A_J. Assign units in order of arrival to see sufficiency. The submitted current becomes q times successive differences of S.

### A physical worst case for many designs at once

Suppose a **single feasible response** h attains the individual upper contacts for every lag. With nonnegative currents that port simultaneously maximizes every proposed drop. An isolated impulse history gives candidate upper values. Nonnegativity of h_0 + Σ h_k T_k(c) for positive k gives a sufficient realization as a cosine density with uniform angle. Orthogonality recovers the coefficients. Midpoint cosine quadrature with n nodes reproduces the required products through degree 2n − 2. The resulting circuit can be simulated independently.

If h is nonnegative and nonincreasing, summation by parts gives a useful ordering.

> Drop at j divided by q equals h_0 S_j minus the sum over i < j
> of (h_(j-i-1) − h_(j-i)) S_i.

A larger earlier cumulative allocation can only relax the present upper constraint. The same holds for a nondecreasing excess drop at the present current, because that current is the new increment. Execute the largest legal increment greedily. Inductively this maximizes every cumulative prefix simultaneously. Idling remains possible because the earlier contributions decay. A missed deadline in this prefix proves failure of all other schedules. Other compatible cores need not have ordered coefficients. Only the dominating witness needs that property.

## 6  How much calibration is necessary?

Add an unknown series voltage φ, odd in current, convex and nondecreasing for positive current, and zero up to magnitude C. It can rise arbitrarily steeply outside the band. The initial measurements lie in this band. The absence of an early excess term is a premise requiring independent support. Consider a command of magnitude A. The delivered magnitude can differ by δ and is read back exactly. A voltage reading has absolute error at most e.

**Minimum range theorem.** Let v_j(x) be the drop on the dominating linear core. If an admissible schedule stays within C and respects B, no new test is needed. Otherwise let b be the least effective exposure above C supporting some schedule x with

> x_j ≤ b,     v_j(x) + 2e max(0, x_j − C) / (b − C) ≤ B   for every j.

If no such exposure exists the two obligations in Section 1 cannot be met. Otherwise the minimum commanded peak is b + δ. Round upward to the instrument grid. A single reset slot suffices when the resulting command, jump, cost and operating conditions are permitted. The lower bound holds even for arbitrary adaptive testing below the required peak.

### Why one measurement suffices

For delivered current s ≥ b, every reference core gives y ≤ h_0 s + e. Here h_0 belongs to the upper witness. Let g be the first coefficient of another compatible core. For C < x ≤ s set w = (x − C)/(s − C). Convexity and the measurement imply

> g x + φ(x) ≤ g (1 − w) C + w (y + e)
> ≤ h_0 x + 2e w.

For x ≤ C the excess vanishes. Every earlier contribution is bounded by the corresponding upper lag times nonnegative current. Since s ≥ b the schedule is sound for every such explanation. The proof uses the same coefficient in the test and the proposed design. Treating the two uncertainty terms independently could impose a larger test. A reading beyond the reference range triggers a fresh check under the enlarged class.

## 7  A certificate against all cheaper tests

Let a proposed peak be too small. Deliver each requested magnitude clipped to b = max(C, A − δ). Use the same dominating linear core in both worlds. Add in just one world a series slope of 2e/(b − C) above C, followed by an arbitrarily steep extra slope above b. At b = C omit the first slope. All measured voltage differences are at most 2e. Return their midpoints. The reference world requires a schedule. A sufficiently steep second slope excludes even the first schedule increment above b. Below b the other world imposes exactly the inequality of Section 6.

![Cumulative deadline obstruction](../assets/exposure.svg)

For any particular schedule the least delivered peak is the maximum over exposed slots of x_j and C + 2e(x_j − C)/(B − v_j). Positive error requires strict linear headroom. At zero error the second expression can be omitted. The planner searches exact breakpoints. To disprove every strictly smaller peak it imposes a strict cap and, at exposed slots with e positive, a strict voltage inequality. Finiteness of the schedule converts those strict tests into a single common cheaper amplitude whenever one exists.

The lower certificate gives cumulative upper values. At each slot try one more unit, granting all earlier upper values. Either arrival, current or voltage makes that extra unit impossible. The last value misses a deadline. The independent verifier replays those inequalities. Lean checks the prefix induction, deadline implication, chord bound and a midpoint lemma. The entire physical reduction has not been mechanized.

## 8  When the response rings

A ringing supply can have negative impulse coefficients. Advancing previous work can then make the next deadline harder. The ordering used in the greedy upper proof fails. The calibration argument itself only needs an attainable componentwise upper kernel when currents are nonnegative. A steep continuation can dominate even a finite amount of negative earlier voltage. Bound that contribution by the peak current times the sum of the negative lag magnitudes.

### A proof on the actual command grid

For a candidate instrument setting use the least guaranteed delivery. Clamp schedule current to this exposure. Translate the linear voltage ceiling and the additional secant inequality into cumulative integer coordinates. At each slot the larger of two linear expressions gives the adverse voltage. Include both inequalities. Clear denominators, divide each row by the greatest common divisor of its integer coefficients and round the right side down. This preserves the set of integer schedules.

For a row a · S ≤ b over a box, minimize each contribution over its interval. If the sum is too large, the box is empty. Otherwise subtract the minimum contributions of all other variables. Divide by the remaining signed coefficient and round in the valid direction to tighten that coordinate. Replay a list of these steps, then check a weighted row contradiction or split an integer interval into disjoint children. A successful proposal supplies the schedule itself. Section 6 supplies the physical meaning of the inequalities.

Checking the preceding command is sufficient because feasible jobs stay feasible at greater exposure. This result concerns the instrument grid. The argument does not claim a continuous amplitude minimum for ringing responses.

### When there is no dominating kernel

The general scheduling routine instead alternates proposed schedules and violating compatible ports. For a lower bound, mix the voltage at several port and time pairs with convex weights. Subtract nonnegative penalties for unused capacity. Minimize each arriving unit’s resulting price over its allowed destination slots. If that value still exceeds the ceiling, all schedules at this delay fail. Otherwise the bounds can leave a gap. Missing proof of a reduction must lead to a weaker result.

## 9  New workloads from a different source

The input to this study was four current recordings from the OpenThread Sleepy End Device archive [27]. We retained all 14,486,912 samples for the cadence audit. The voltage targets are simulated. Within each file we used four contiguous quarters of 20-row averages. Around the first maximum in each quarter we took twelve bins, normalized the maximum to 50 mA, clipped negative values, rounded to 1 mA and appended four idle slots. Each command interval is 200 µs. These are newly proposed workloads.

![Minimum permitted acquisition amplitude on the workload grid](../assets/prices.svg)

The fixture permits up to 35 mA in tenths of a milliampere. Delivery can vary by 0.05 mA, with exact readback. Voltage error in a purchase is 0.2 mV. Each job has one simulated 10 mA impulse history. The first 15 slots are available for work, with at most three slots of delay. The peak mean drop must stay within 17 mV over all 16 slots. The enlarged class is linear through 10 mA and admits the unknown excess term above it.

Three synthetic rails use series resistance and one or more parallel RC sections. The fourth uses a damped RLC section. The planner sees the pilot and proposed load. We recorded its decisions before scoring the held-out loads. Public inputs and local hashes provide no outside custody. The four files represent three device families. Nearby workloads and shared circuits are dependent. No device population ranking follows.

## 10  Which expense disappeared?

The 48 monotone cases gave 31 attainable prices within the fixture range. Three needed more current. Fourteen admitted no finite price for this brief. The maximum-range rule could qualify the same 31 cases by always buying the permitted maximum. Fork avoided buying a test on the 17 cases in which it could not guarantee success. Such a test could still have value under a different objective.

| Acquisition policy | Tests | Slot charges | Qualifiable |
|---|---:|---:|---:|
| No extension | 0 | 0 | 0 |
| Capacity constraints alone | 42 | 126 | 28 |
| Always use 35 mA | 48 | 144 | 31 |
| Minimum proved peak | 31 | 93 | 31 |

The capacity rule proposed six illegal peaks and skipped those tests. Direct 50 mA replay was unavailable throughout. Every method had the same pilot and one optional new acquisition. The table scores the availability of a guarantee by the proven price. It does not measure real cost or equal CPU time.

### Two different failure tests

The linear analysis correctly classified all 64 original simulated designs, with 16 passes. A series law silent through the maximum possible 35.05 mA delivery and rising at 2 ohms above it overturned all 16 passes. Under the separate 0.65 ohm onset at 10 mA, all 31 purchased jobs rejected the linear-only explanation. Of their proposed schedules, 29 violated the held-out limit. All 29 were refused. One of the other two was also refused. All 31 linear reference trials passed. Across 188 ngspice comparisons covering 174 distinct decks the largest error against independent integration of the circuit response was below 0.000013 mV.

In a supplementary control with a common scheduler, the maximum-current rule cleared 31 to 34 linear trials across six error and delivery choices. The minimum-range rule cleared 31 throughout. Equal guaranteed coverage can coexist with different realized results.

The original algorithm abstained on all 16 ringing prices. After seeing that failure we applied Section 8. Fourteen qualified on the command grid and two exceeded its range. Integer optimization in per-slot coordinates agreed on all 64 discrete prices or absence of a legal command. This is a post hoc extension. Future tests should hold out new physical response structures.

## 11  Choosing among instruments

A lab may offer a higher range with a less precise meter. Buying the widest range can still leave an earlier, smaller current insufficiently protected. We now allow uncertainty in the current readback as well as in delivery and voltage. The actions in this section are individually priced reset measurements. A command is a single positive hold. No other data may be taken between resets.

### The two error channels

Meter i costs c_i credits. At command a_i its true current s lies within δ_i of a_i. Its reported current lies within η_i of s, and its reported voltage within e_i of the true mean. Write H for the first gain of the common upper witness and H_j for its lag j. Every candidate is linear through C. Define

> b_i = a_i − δ_i     ·     D_i = 2 min(δ_i, η_i)     ·     E_i = 2e_i + H D_i.

The first quantity is the least delivery. The second is the largest difference between two deliveries compatible with the same reported current and command. The third is a voltage difference. Using the full current tolerance twice when the delivery constraint is tighter would overprice the information.

### A continuum of possible mechanisms

Use the same enlarged class of convex series laws as in Section 6. For a set S of tests retain those with b_i greater than C. Place the origin, (C, HC) and the points (b_i, H b_i + E_i) in the current and voltage plane. Write g for their lower convex hull, viewed as a piecewise linear function. Let T be the largest current among these points.

**Portfolio theorem.** Subject to the specified trial cap, the minimum worst-case cost of a strategy meeting the two obligations in Section 1 equals the least cost of a set S for which a legal grid schedule x satisfies

> x_t ≤ T    and    g(x_t) + Σ from i = 0 to t − 1 of H_(t−i) x_i ≤ B.

At each slot t, B is the voltage ceiling. H and the earlier coefficients must be attained simultaneously by a compatible core. A fixed batch achieves the optimum, even when a competing policy can respond to the individual readings. Early termination can change realized expenditure.

## 12  The same reports on every cheaper branch

**Sufficiency.** Take any report compatible with a linear reference. If its delivery was t in the reference and s in a compatible alternative, then t ≤ s + D_i. Write f for the alternative instantaneous response, combining its linear term and its series law. The two voltage intervals imply

> f(s) ≤ H t + 2e_i ≤ H s + E_i.

Since f(C) ≤ HC and C < b_i ≤ s, convex interpolation gives f(b_i) ≤ H b_i + E_i. Thus f is no greater than the lower convex hull on the tested range. The earlier contributions have their simultaneous upper bound because all scheduled currents are nonnegative. The displayed schedule is safe under the specified model on every reference-compatible branch. The policy may refuse other reports.

**Necessity.** Choose one linear reference with the entire upper kernel. Answer every offer, whenever asked, with the following fixed pair.

> Current readback    b_i + D_i / 2
> Voltage readback    H (b_i + D_i) + e_i

This is a reference report at delivery b_i + D_i. Follow that script to a leaf. The policy must issue a schedule. Let S be the distinct tests on this path. A second machine can use exactly the same kernel and take the instantaneous response g from the hull of S. For a selected test, g at b_i is at most the top of the reported voltage interval. At b_i + D_i it is at least the bottom. Continuity supplies a delivery producing both reported readings. It need not be the lowest delivery.

Continue g beyond T with enough slope to violate B at the next grid level even after the greatest possible negative earlier contribution. Tests unable to exceed C on worst delivery receive the same response in both worlds. The issued schedule must therefore obey every inequality of Section 11. The cost of its distinct tests cannot exceed the cost of the path.

### The order of the quantifiers

The reports are fixed before the strategy runs. The opposing mechanism can depend on the reached leaf. Each failed superset covers all of its subsets on this script. The verifier checks that the supplied failures cover every cheaper path. `Reset.lean` formalizes the policy reduction and scalar inequalities. The hull construction and its physical interpretation are separate arguments.

## 13  Two meters that need one another

Five units arrive at once. All must be served within two slots with a 3.6 mV ceiling. A pulse of 0.99 ± 0.01 mA followed by zero produced 0.97 and 0.48 mV, each within a 0.01 mV allowance. The constructed history admits simultaneous upper coefficients 1 and 0.5 ohms. The first slot cannot exceed three units. Doing only two would require at least three in the second, for a drop of at least 4 mV on that core. The required schedule is (3, 2) mA.

![Excess voltage bounds from two imperfect instruments](../assets/meterpair.svg)

The linear band ends at 1 mA. The precision meter guarantees 2 mA with a combined excess cap of 0.08 mV. The wider meter guarantees 3 mA with a cap of 0.58 mV. Together they give 3.58 mV for each scheduled slot on the worst reference-compatible report. Alone each admits failure. The least single sufficient test costs nine credits.

### An actual report can oppose the revision

Two synthetic readings of 2.03 and 3.06 mV with corresponding current readbacks in mA give a peak bound of 361/102 mV. A second pair of readings, 2.1742 and 3.3484 mV, admits a convex loss that limits the output to 400 of 500 required pC. Both cases retain error in both channels.

The payoff of buying one meter can increase after buying another. Bounds for greedy strategies based on diminishing returns [34] need their own hypotheses. This example establishes possibility, with no estimate of prevalence.

## 14  Recovering a mean from a raw waveform

A scope record may contain irregular timestamps, finite channel error and points near a switching edge. Discard points whose timing intervals touch the edge. If voltage has a within-slot slew bound L and timing uncertainty δ, enlarge the voltage error to e + Lδ. A sample bounds each other time by two cones with slopes of magnitude L. Take the pointwise minimum of upper cones and maximum of lower ones.

![Equal samples at two times permit different mean voltages](../assets/rawbounds.svg)

If the inflated observations are consistent, the two envelopes are admissible and attain the extreme integrals in the inflated model. With endpoint heights a and b separated by d, the area above their interpolating line on an upper interval is

> ((L d)² − (b − a)²) / (4L),    for L > 0.

The formula follows by intersecting the two lines. For zero slew the signal is constant. Forward and backward passes suffice. No continuity is assumed between slots. The clock relaxation can enlarge the true set.

A held impulse also has a single unknown amplitude. Dividing each voltage box by the current interval provides valid outer bounds, but a witness must pass every slot at the same amplitude. Intersect the amplitude restrictions before accepting the witness. The 62 simulated reset imports used 48 distinct waveforms with a supplied current channel. Exact acquired bounds are retained for each slot. A narrower return can contradict the planned delivery range. The widest interval was under 0.010661 mV. These are synthetic tests of the reduction.

## 15  Would a single instrument have sufficed?

We kept all sixteen workloads and the four exposed networks, then added a two-node RC ladder and an inductively coupled loaded node. The planner received the impulse for each. We fixed a menu of five instruments, with two acquisitions and ten credits available. Each trial consumes three slots including reset. The claim, deadlines and workload grid from Section 9 are unchanged.

| Selection | Guarantees | Tests | Credits |
|---|---:|---:|---:|
| No extension | 0 | 0 | 0 |
| Least-cost sufficient portfolio | 61 | 61 | 180 |
| Best informed single test | 61 | 61 | 180 |
| Lowest-cost 35 mA | 60 | 96 | 288 |
| Most precise 35 mA | 61 | 96 | 960 |
| Bayesian D-optimal | 40 | 192 | 672 |
| Uniform, expected | 441/11 | 1632/11 | 5568/11 |

The reference enumerates twelve affordable sets and solves a direct integer allocation for each job and set, 1,152 solves in all. It computes the convex bounds by checking all chords. The separate price certificates agreed on all 96 minima or refusals. D-optimality uses three local hinge coefficients with an independent Gaussian prior. These methods have the same laboratory allowance and different computation. All scores concern the ability to guarantee service on every reference branch.

**Negative result.** The cheapest sufficient single purchase matched the portfolio method everywhere. The complementarity construction is not representative of this panel. The 96 cases reuse signals and networks. They are not independent draws.

### What was simulated

All 32 new original voltage peaks from ngspice were contained by the predicted intervals. Fifteen passed the linear claim, sixteen failed and one remained open. Of the 61 selected purchases at nominal delivery, all 61 linear trials cleared. On adding a hidden slope of 0.65 ohm above 10 mA, 59 proposed schedules breached the limit, two cleared and there were no observed false clearances. Only the selected rule was scored on these returned values.

## 16  When a better meter cannot help

For each allowed delay, the set of schedules contains all schedules at smaller delays. Minimum cost cannot increase. Proving equal optima at two endpoints proves the entire interval between them. The checker requires a complete interval cover and both proofs at each price transition. The price, slot budget, load grid and completion date are separate constraints.

![Price plateaus and reasons for refusal](../assets/costdelay.svg)

In the accelerator example, an extra 100 ns of flexibility reduces a two-credit purchase to one. Both complete by slot ten. The comparison itself does not authorize a changed deadline.

### Diagnose a refusal

Grant the tester either perfect sensing through the largest guaranteed delivery or complete knowledge that the response stays linear. Among the 35 unguaranteed cases at three slots of delay, 29 already admit a linear core on which every schedule fails. On six, perfect sensing at the guaranteed range still admits an adverse continuation. Greater precision alone cannot repair either obstruction.

This retrospective sensitivity analysis covers all fifteen delays for 96 cases. It used 321 endpoint proofs for 1,440 prices. Relaxing through the last completion slot made five guarantees cheaper and added one. All six changes occurred on the same underlying load shape. A direct comparison solves every instrument combination at every delay and the two diagnostic relaxations at the submitted and largest delays, for 17,664 integer programs. The fixed physical claim remains conditional throughout.


## 17  From startup transients to stationary loss

A robot drive supplier offers a proposed current spectrum. The designer has a fixture sweep, a candidate decoupling bank and a cost for each additional measurement. If two admissible sources predict opposite decisions, returning one fitted source hides the reason that a release could be wrong. A useful verifier must expose a failure, explain how to distinguish it, or explain what the permitted experiment cannot reveal.

### What is already available

Feasible sets and goal-directed uncertainty are established in set membership, optimal recovery and prediction-oriented identifiability [1-4]. Active discrimination seeks an input that forces uncertain response sets apart [5]. Bayesian decision-region methods can instead target information about a class [6]. Estimating an impedance from positive measures, including optimality and uncertainty results for Stieltjes functions, has close precedents [7]. Battery experiment design already optimizes frequency sets [8].

Counterexample-guided synthesis, simulator falsification and independent proof checking also predate this work [9-11]. Inverse Witness already returns checkable alternative states, scalar bounds and a minimax next reading for bounded linear acquisitions [12]. Those three operations alone cannot establish a new contribution for Fork.

### The hypothesis examined here

Can a verifier price the **physical assumption** that makes a cheap experiment sufficient? Specifically, can it certify how the optimal portfolio changes as arbitrary extra electronics are allowed in series, supply actual circuits on the losing side, and price a redesign whose correctness no longer depends on that assumption?

We also ask how soon a derived claim becomes knowable when the instrument returns digital codes. A proof may rule out every earlier intervention yet still be a poor policy for a fleet. Sections 34 through 41 explore that distinction. Priority remains open.

### Design choice

Power delivery offers measured port data, an independent AC simulator, and consequential claims an engineer can write in units. Transistor benches such as AnalogGym [13] emphasize design performance under a given model. Mechanical actuation would require controlled load and force references. Quantum devices would require a different treatment of statistical observations. We make no comparative market-size claim.

## 18  Evidence and executable physics

Let y be a finite vector of responses, each associated with a specified channel and physical condition. A component report v with radius e admits all y with |y_i - v| ≤ e. Intersect the reports. Do not reduce e by repeating a reading without an independent error model.

A claim is p(y) ≤ b, where p contains a constant and a linear functional. For distinct stationary tones carrying orthogonal RMS currents I_i, one-port loss under the stated small-signal model is

> P = Σ I_i² (R_s + Re Z_i) .   A² × mΩ = mW

R_s is a separate known series path. The observations describe Z alone, with the positive-frequency imaginary convention exp(+jωt). This quantity excludes DC dissipation, temperature rise, harmonics generated by nonlinearities and effects of a changed operating point. A power converter can present an active impedance. Its passivity must be justified at the stated port.

### An unknown number of modes

For block g, let μ_g be any nonnegative distribution of mass at most M_g on a closed interval. Its contribution is the integral of a vector k_g(t) against μ_g. Add the contributions of independent blocks. The allowed support can be continuous. A point mass is a concrete component, and finite distributions give circuits. We assume rational response kernels with denominators proved positive everywhere on each interval.

| Unit mode | Complex response at frequency f | Interpretation |
|:--|:--|:--|
| R | 1 | Resistance |
| L | j f / 1000 | Inductive reactance normalized at 1 kHz |
| RC | 1 / (1 + j f/u) | Relaxation with pole u |
| RL | j f/u / (1 + j f/u) | Parallel lossy inductive mode |
| RLC | 1 / (1 + jQ(f/u - u/f)) | Parallel resonator at u |

A nonnegative sum of the listed modes in series is passive. The converse need not hold for a submitted cap, pole range or quality factor Q. These choices define assumptions that can be rejected. A thermal adapter shows how to replace the kernels without changing the verifier. Arbitrary nonlinear dynamics remain outside this core.

## 19  Counterexamples and proof obligations

Write the evidence and other linear constraints as Ay ≤ d, and the task as b₀ + cᵀy. A finite feasible circuit with task above b refutes the claim that every admissible circuit passes. A second feasible circuit below b establishes ambiguity. Neither result identifies what sits on a physical bench.

### Upper certificates over every allowed pole

For nonnegative row prices λ, take the residual vector r = c - Aᵀλ. Supply a nonnegative cap u_g for each block, with rᵀk_g(t) ≤ u_g everywhere on its support. Positivity and the block mass caps imply

> b₀ + cᵀy ≤ b₀ + λᵀd + Σ M_g u_g .

A sign change gives a lower certificate. With zero objective a strictly negative upper bound proves the constraints inconsistent. An existence witness is required for a universal pass or fail. An empty model can never establish an engineering decision.

Numerical search uses SciPy HiGHS on restricted supports. Violations of the proposed dual inequality between sites suggest additional columns. The checker receives rational atoms, prices and caps. It reconstructs the input constraints and multiplies by proved positive denominators. Integer Bernstein coefficients certify each polynomial sign over a full interval or over recursively bisected subintervals. Nonnegative controls are sufficient. A work limit or a difficult internal zero can leave a valid inequality unproved. The checker declines it. A successful search has no authority to override that failure.

### What the certificate means

The displayed lower and upper values are rounded outwards. The witness values are also bracketed. A small certified gap bounds how much a better adversary could change a reported extremum. A missing endpoint is unknown. The strongest discovered violation carries a concrete circuit only when a feasible witness is available. A proof of infeasibility triggers a model review.

We evaluate nested mechanism sets. A rejected prefix excludes that simpler model. The final ruling always uses the submitted full envelope. A compatible prefix provides no evidence against later mechanisms. When even the full model fails, a separate expansion retains the measurements and records the changed assumption.

## 20  What an experiment buys

For tolerance τ > 0, call a pair material if p(x) ≤ b ≤ p(y) and p(y) - p(x) > τ. We deliberately include equality at either endpoint in this separation criterion. A fixed portfolio succeeds if no surviving pair is material. This bounds the width of any remaining interval crossing b. It need not settle the binary decision.

### Upper and lower cost certificates

Two alternatives admit a common result for a measured coordinate precisely when the predicted difference is at most twice the error radius. For a proposed batch, make two copies of the feasible problem, impose those overlaps and the crossing conditions, then maximize p(y) - p(x). A checked upper bound at most τ proves sufficiency. Otherwise a material pair demands a test with disjoint reports. Take the cheapest set hitting every discovered demand, then challenge it again. A tight upper proof and a matching lower price certify the least fixed cost. An empty demand gives a concrete impossibility result.

For adaptive policies, assign one proposed report to every action. For each material pair, mark the actions on which that report cannot be shared. If every batch cheaper than K leaves some pair unmarked, no deterministic policy of worst-case cost below K can succeed. Follow the proposed reports down the policy tree. Every affordable prefix still has an opposing pair, so it is reachable and cannot stop. The same argument holds when the entire script could never occur in one world. The pair may depend on the prefix. This is the transcript lower bound formalized in Lean.

A fixed optimum and an adaptive lower bound can differ. Without equality the program reports a gap. It never promotes a batch lower bound into an adaptive one.

For a servo example with a contact, lead, relaxations and Q = 22 resonances, the common script forces both 80 kHz and 8 kHz tests in the worst case. The first purchase reveals that the simulated resonance violates the limit, costing five credits. The flat path requires both purchases, costing twelve, to certify [170.04, 173.16] mW. A worst-case price is compatible with early stopping in use.

### A deliberately local information estimate

For the first opposing pair only, put equal probability on each alternative and assume independent uniform errors. Overlapping boxes have equal density. If their overlap is fraction v of either box, information gain is 1 - v bits and expected binary error reduction is (1 - v)/2 when the pair has different labels. If both labels pass, the binary error reduction is zero. These numbers do not describe a population prior. The deterministic bound uses no probability model.

## 21  Exact decisions require different evidence

**Proposition 1.** Let the feasible response set X be convex in a finite-dimensional space with points strictly on both sides of the threshold. Let V be the span of differences X - X. Tests have additive positive prices and independent bounded errors. The least worst-case cost of a deterministic procedure that always gives the correct binary answer is the least price of a set whose noiseless rows span the task on V.

### Proof

If the task is a linear combination of purchased exact rows on V, subtract any known feasible reference, evaluate the combination and add back the reference task. This recovers the numerical value. Such a batch suffices.

For necessity, choose a relative-interior point x₀ of X exactly at the threshold. Mix a little of any relative-interior point with each strict witness, then interpolate between them. Follow an arbitrary correct policy on the reports of x₀. If the noiseless rows along this branch do not span c on V, a direction v in V exists with those rows zero and cᵀv = 1. For small positive h the two points x₀ ± hv remain feasible. Every positive-error reading on the branch admits the center report for small enough h. The policy stops on both points with one answer even though their labels differ. This is impossible.

### A finite quotient of an infinite mode family

Multiply the response vector of a block by a common positive denominator. On a nontrivial interval, its span equals that of the vector polynomial coefficients. A linear combination annihilating every sample annihilates the polynomial identically. A singleton contributes its sole vector. With strict evidence slack the restricted span of differences is unchanged. Without it, finite witness differences and global identities give inner and outer spaces. Distinct costs then give a bracket.

A thermal example has seven independent response directions. A noisy report costing one credit attains the width target. Exact early rise plus an exact late-minus-early difference cost five and recover the requested late temperature. A separate direct exact reading costs eight. Removing exact readings makes worst-case binary classification impossible. The example uses a noiseless limiting case. Equality of task values is a useful quotient for the final decision, but two such worlds can still predict different measurements.

## 22  A single resistor fits the terminal menu

**Proposition 2.** At m distinct positive frequencies, prescribe any finite complex impedances with nonnegative real parts. A series-parallel circuit with one resistor, 2m ideal inductors and 2m ideal capacitors interpolates the values. With the resistor and topology fixed, a selected internal inductor voltage can grow without bound without changing any listed terminal response.

### A constructive interpolation

Sort frequencies f_i, put s_i = f_i², and choose interlacing poles p₁ = 0 and p_i = f_(i-1) f_i for i > 1. Given real reactances v_i, define

> A(u) = Π (u - s_i) / (u - p_i)
> H(u) = A(u) [ d + Σ v_i / (f_i A′(s_i)(u - s_i)) ] .

The apparent poles at the samples cancel, giving f_i H(s_i) = v_i. All residues of A at its poles are negative by interlacing. Take d large and positive so the bracket is positive at every pole. Then H is d plus a sum of b_i / (p_i - u) with positive b_i. The reactance f H(f²) is a series inductor, a capacitor and m - 1 parallel LC tanks [14].

For target r_i + jx_i choose R larger than every r_i. Write h_i for the nonnegative square root of r_i(R - r_i). Interpolate the reactances X_i = R h_i / (R - r_i) and Y_i = x_i - h_i separately. Put jY in series with the parallel connection of R and jX. At the samples the parallel connection is r_i + jh_i, including r_i = 0. Increasing d in Y preserves every sample, while the voltage across its first inductor grows as I_i f_i d.

![Equal terminal readings, different internal stress](../assets/hidden.svg)

The formula with exact radicals gives the identity. Rational interval arithmetic bounds its coefficients. The rounded circuit and ngspice provide separate approximate checks. Darlington synthesis already uses one terminating resistor [15]. The specific finite-menu construction is a proof device. Component sizes, finite Q and manufacturing tolerances are unconstrained.

## 23  The price of admitting an omitted port

Consider a common contact R and optional lead inductance. Add a passive one-port in series. At every listed frequency each added real or imaginary component has magnitude at most ρ. Proposition 2 makes the real corrections h_i independently selectable in [0,ρ], with zero imaginary corrections if desired. The nominal pilot admits R in [A,B] with A > 0 and a common lead, and does not measure loaded real coordinates. Let C = (A+B)/2. Require the loss at C to lie within τ/2 of the limit.

For a paid set S, D_i is the smallest full error diameter at i or infinity if unobserved. Define c as the least of B - A and every paid real diameter, including off-load ones. For nonnegative weights w_i = I_i², set

> W(S,ρ) = Σ w_i min(D_i, c + 2ρ) .

**Theorem.** For 0 ≤ ρ ≤ A the minimum worst-case cost for every crossing to have width at most τ equals the cheapest fixed price with W(S,ρ) ≤ τ. Deterministic adaptation cannot lower this price.

### Proof

The real pilot limits contact variation to B - A + ρ. Sharing any new real reading limits it to the corresponding error diameter plus ρ. Thus two contacts can differ by at most c + ρ. Adding their corrections and using any direct reading bounds each loaded difference by min(D_i, c + 2ρ), proving the upper bound.

Answer every real test with C and every imaginary test with the common inductive value. For any resulting subset take R₋ = C - ρ - c/2 and R₊ = C + c/2. These values are admissible. At a loaded coordinate with clipped diameter d_i, take corrections ρ + (c - d_i)/2 and (d_i - c)/2. Both lie in [0,ρ]. The two effective resistances are C ± d_i/2. Elsewhere use corrections ρ and zero. The shared reports and pilot remain compatible.

The resulting task gap is W and the midpoint is the nominal loss at C. If W exceeds τ the two worlds straddle the limit strictly. Section 20 applies with the same report script for every cheaper subset. This proves the matching lower bound. If the centering condition fails the converse need not follow.

The special feature is simultaneous physical realizability of the two loss functions using arbitrary passive residuals. Treating those corrections as unrelated numerical errors without a synthesis proof would establish only an outer bound. Proposition 2 supplies the matching networks.

## 24  What changes the optimal test?

The contact example has a nominal resistance of 16.5 mΩ, a 1.2 mΩ known path, and RMS currents of 3 A at 8 kHz and 2 A at 80 kHz. The load limit is 230 mW. The allowed crossing width is 4 mW. Test prices and radii are declared inputs, not observed market costs.

![Optimal cost as omitted impedance grows](../assets/curve.svg)

| Allowance in mΩ | Minimum | One sufficient frequency set |
|:--|--:|:--|
| 0 through 1/260 | 1 | 150 kHz |
| above 1/260 through 24/325 | 2 | 16 kHz |
| above 24/325 through 11/100 | 7 | 8 kHz |
| above 11/100 through 3/20 | 9 | 8 and 16 kHz |
| above 3/20 | 12 | 8 and 80 kHz |

For each attainable set of measurement precisions keep the cheapest batch. Its width is piecewise linear in ρ. Saturating each measured coordinate in order gives a rational switching radius. A price is optimal where its protection reaches beyond that of every cheaper set. Once a radius-independent direct batch matches a lower bound, monotonicity extends the result to all larger allowances. Otherwise the checker leaves the tail unresolved.

The general solver matched the theorem at fourteen allowances. Nine later checks included the four breakpoints. All fixed prices matched. At 0.150001 mΩ the generic adaptive lower bound was only seven, while the theorem gives twelve. All 23 compiled certificates attain the matching adaptive bound using ordinary dual bounds and opposing circuits. At 1 mΩ the best cheaper batch costs nine credits and leaves 10.8 mW of uncertainty. ngspice reproduced 224.7 and 235.5 mW for those two circuits. The twelve-credit batch limits any remaining crossing to 3.12 mW. The 1-to-12 change quantifies dependence on an assumption. It is not an algorithmic speedup.

## 25  How much hidden structure can matter?

**Proposition 3.** For every m ≥ 2 there is a common set of complex readings and a load such that every admissible series sum of at most m - 1 resonators passes, yet a sum of m admissible resonators fails. The count refers to a particular positive modal representation. It is not an intrinsic circuit degree bound.

Use octave tones f_i = 2^i Hz for i from 0 through m - 1, each carrying 1 A RMS. A known 1 mΩ path dissipates m mW. Extra parallel resonators in series have fixed Q ≥ 2m and total peak weight at most m mΩ. Reports for the extra impedance at every tone are 0.5 + j0 mΩ, with radius 0.5 mΩ per component. The extra loss budget is m - 1/2 mW.

### A sparse model cannot reach the limit

Each center lies within a factor strictly less than √2 of at most one tone. At every other tone the squared detuning (f/u - u/f)² is at least 1/2. Set η = 2/(2 + Q²). With k resonators, at most k exceptional tones contribute up to 1 mW each by the data. Each remaining tone contributes at most mη. Hence the extra loss is at most k + (m - k)mη, strictly below the limit for k ≤ m - 1.

### A constructive violation

Place one resonator at each tone with weight a = 1/(1 + (m - 1)ξ), where ξ = 4/(4 + 9Q²). Off-center absolute detuning is at least 3/2. Every real sample is at most one and each imaginary magnitude is at most 2(m - 1)a/(3Q) < 1/2. The diagonal terms alone contribute ma > m - 1/2. The inequality uses m(m - 1)ξ < 1/2. A quarter-weight tank provides a passing world.

![A load requiring many modes](../assets/order.svg)

At m = 16 and Q = 40 the constructed extra loss is at least 3601/226 mW. A single mode cannot exceed 347/267 mW. The ratio exceeds 12.26. This gap concerns a restricted model, helps explain false confidence, and is not a measured performance advantage. Both bandwidth and Q grow with m.

## 26  How fragile is a verified design?

A tighter operating limit can repair a failing design. A second issue is whether the repaired design survives a missing mechanism. We compute both directions, keeping evidence fixed throughout.

### Price an omitted series mechanism

Let h represent an additional passive one-port whose sampled real coordinates lie in [0,ρ] and imaginary coordinates in [-ρ,ρ]. For a dual residual r, its largest added contribution is ρ times the support

> S(r) = Σ_real max(r_i, 0) + Σ_imag |r_i| .

Consequently every nominal dual upper bound U extends to U + ρ S(r). This also handles evidence constraints, since the residual includes their prices. For a feasibility problem that includes a violation constraint, a negative nominal intercept β excludes every radius below -β/S(r) when S(r) > 0. A zero slope with negative intercept excludes all sizes. A finite counterexample yields an upper bound on the infimum. The dual uses the closed threshold. The attack must violate it strictly.

A separate calibration calculation permits each observation radius to increase by one common amount. Normalize the total price on these inequalities to at most one. A negative certified intercept bounds the necessary increase from below. The largest excess residual of an explicit model bounds it above. These are two different notions of discrepancy.

### A revision that barely passes

For the servo example, the checked loss interval before intervention is [166.16262, 392.79163] mW. Scaling every RMS current by the same factor scales both bounds quadratically if it preserves the source and operating point. At 76.52% of the original currents the loss is bounded above by 229.99170 mW. Another basis point is already refuted by a feasible circuit.

An added port with maximum sampled component about 1.09 µΩ can reverse that decision. The bracket on the infimum is [1.09152, 1.09231] µΩ. Even two extra resonators at Q = 2 suffice within 1% of the bound. Their component sizes may be impractical. A separate 1 mΩ allowance yields a largest proved current setting of 75.28% on this grid, with a 229.96530 mW ceiling. Neither allowance was measured. The result is a design tradeoff.

## 27  Replacing a measurement with a design

At one operating tone, add a shunt with impedance w = r + jt, r > 0 and t ≠ 0. A source with total impedance z = x + jy supplies the shunt and load. For a fixed current I and terminal ripple cap V, write k = V/I. The task is |zw/(z+w)| ≤ k. The source readings precede this interconnection.

### A sharp rule for any passive source

Suppose x ≥ d ≥ 0 where d is known series resistance, and this tone has no prior report. Holding the other measurements fixed, every x > d and y is available by passive interpolation. For s = |w|² the exact half-plane condition is

> (k + d) s ≤ k² (d + r) .

To see why, set a = k² - s. The numerator of the squared clearance is F = k² |z+w|² - s |z|². If a ≤ 0, varying y makes F negative because t is nonzero. Otherwise

> aF = (ay + k²t)² + (ax + k²r)² - (ks)² .

The minimum on x ≥ d occurs at x = d and y = -k²t/a. The condition follows by taking a nonnegative square root. It itself forces a > 0 when t ≠ 0. For a rectangular tolerance range, test the largest |t| and both r endpoints by convexity.

| Candidate | Cost | Bounded-source result | Any passive source |
|:--|--:|:--|:--|
| No added branch | 0 | 76.87 mV witness | Unbounded |
| Ceramic example | 1 | 52.72 mV witness | 42.04 mV witness |
| Polymer example | 2 | ≤ 27 mV | 46.72 mV witness |
| Damped bank | 3 | ≤ 15 mV | ≤ 20.15 mV |

At 80 kHz, 2 A and a 40 mV limit, the cheapest verifiable option changes. The bounded proof clips a polygon with certified supports, checks edge extrema and adds a quadratic interpolation remainder for component tolerances. The numbers describe a synthetic catalog. A shunt alters currents. Source loss, capacitor heating, transients, stability and other frequencies need separate claims.

## 28  Evaluation with measured response data

We reused the MIT-licensed BIT-EIS archive [16]. The target here is a hypothetical two-tone load, different from the dataset authors' temperature task. We did not acquire any waveforms. The impedance samples are real. Their weighted sum is a proxy for what the linear loss model would predict under the proposed load.

> P_proxy = 0.65² Re Z(100 Hz) + 0.40² Re Z(1 kHz) .
> Limit 11.8 mW.   Requested crossing width 0.7 mW.

The study uses 80 development and 71 assessment sweeps with disjoint cell-identifier suffixes. Only three identifiers occur in assessment. Temperature, state of charge and repeated sweeps can induce dependence. The pilot uses 10 kHz, 10 Hz and 1 Hz. We assume component radii of 0.32 mΩ. Each selector may buy one of seven further complex readings for at most eight credits. Both operating tones remain reserved. Every paid probe counts, including an inconclusive outcome.

### What is held fixed

Selectors receive the pilot and a common precomputed set of action features. The development pool supplies rewards and a prior for policies using them. All choices are frozen before their purchased observations are consumed. A content lock binds the forecasts before a scoring routine reads the two targets. This is an auditable retrospective split. All data were locally available and no outside custodian controlled the reveal.

A single-pole nonnegative fit provides a plug-in guess and a local Jacobian for D-optimal and task-focused c-optimal designs. Other rules rank the extreme pair, solve finite-grid minimax problems, challenge the fitted model, cut weighted cross-label edges or regress action rewards from the development pilot vectors. The latter is a fitted one-step policy. These are implemented variants, not reproductions of full experimental pipelines in the cited papers.

A common checked decision rule follows each paid reading except for the plug-in estimate. This isolates the choice of measurement. A strong learned measurement policy can use the same certificate interface. No language model, causal-graph discovery package, or live laboratory agent was evaluated head to head.

## 29  A negative result for the proposed selector

| Selector | Correct | Decided | Wrong pass | Queries | Cost | In range / finite |
|:--|--:|--:|--:|--:|--:|--:|
| Fork | 57 | 57 | 0 | 19 | 43 | 39 / 63 |
| No query | 42 | 42 | 0 | 0 | 0 | 41 / 63 |
| Random | 55 | 55 | 0 | 21 | 67 | 39 / 63 |
| D-optimal | 48 | 48 | 0 | 21 | 68 | 41 / 63 |
| Goal c-optimal | 54 | 54 | 0 | 21 | 44 | 37 / 59 |
| Pair discrimination | 56 | 56 | 0 | 21 | 76 | 39 / 63 |
| Minimax grid | 59 | 59 | 0 | 21 | 60 | 39 / 62 |
| Model falsification | 59 | 59 | 0 | 21 | 53 | 40 / 63 |
| Decision edge cut | 59 | 59 | 0 | 21 | 42 | 39 / 63 |
| Learned Q | 60 | 60 | 0 | 21 | 63 | 40 / 63 |
| Single fit | 68 | 71 | 2 | 21 | 68 | No interval |

All 71 cases enter the first two columns. The final column reports measured proxy containment among finite intervals. The single fit makes uncertified guesses, with two false releases, one false rejection and mean absolute error 0.2952 mW. A constant pass guess also gets 68 correct. All checked methods missed all three above-limit cases. None proved a violation. Fork returned 57 passes, eight inconsistent inputs and six ambiguous outcomes. Four paid readings left the decision open.

### What the comparison supports

Fork resolved fifteen more cases than taking no reading. The edge method resolved two more than Fork and cost one credit less. The learned policy resolved three more. Across the three held-out identifiers, Fork minus learned correct fractions were -0.0455, 0 and -0.0909 after rounding. We enumerate eight sign configurations and 27 ordered cluster resamples. The archive includes the draws and their percentile endpoints. With three clusters the smallest two-sided sign p is 0.25. No population ranking follows.

A fixed worst-case width target and maximizing expected binary decisions are different objectives. A guaranteed portfolio can need more than the one allowed purchase in this benchmark. The first action alone inherits no multi-action guarantee.

## 30  When a better fit removes every answer

The pilot can hide model error. In an exploratory test after scoring, we revealed all 41 common frequencies for each assessment sweep. We computed the smallest uniform component radius that admits the whole sweep. The median for a contact, ideal inductance and an arbitrary positive RC spectrum lies between 0.34944905 and 0.34944960 mΩ. At the original 0.32 mΩ assumption, 40 of 71 spectra are provably incompatible. Only eight were rejected by the pilot.

![Per-sweep mismatch radius](../assets/discrepancy.svg)

### A plausible expansion with a cost

Adding an independent positive RL spectrum makes all 71 common assessment sweeps compatible with the assumed radius. Its median necessary radius lies between 0.02492047 and 0.02493668 mΩ. This supplies an alternate terminal representation. It does not show that fixtures or lossy leads caused the mismatch.

Return to the frozen pilot and the same purchased readings. Under the expanded model all 71 derived targets are contained, compared with 39 of 63 finite original intervals. The median finite width grows from 0.6003 to 7.8895 mW. Every decision becomes ambiguous. In 24 further LFP sweeps labeled by state of charge, with uncertain device identity, the pattern recurs. Using only pilots, containment moves from 11 of 21 finite intervals to 24 of 24 and the 21 decisions disappear. All 24 proxies are below the threshold.

### Interpreting "coverage"

The measured proxy itself would have radius 0.1864 mW under the same assumed component errors. Only 53 of the 63 original finite intervals even overlap that band. The checks concern deterministic compatibility. They are not calibrated confidence intervals. These exploratory analyses reused outcomes and cannot rescue a failed primary comparison.

## 31  A stress panel with hidden circuits

We generated 48 designs from six component recipes with eight parameter variations each. They include a terminated ladder, one or two hidden resonances, sharp Q = 420 peaks outside the stated Q = 22 class, and overloads above the peak cap. The generator writes numeric ngspice networks directly. It never calls the solver's modal response function.

All methods begin with identical noiseless simulated evidence per case. Half the cases add two pilot frequencies 2% above the loaded tones. The active methods can spend twelve credits on at most two additional readings. Unlike the archive, the menu includes direct purchases at the two operating frequencies. The evaluator recomputes all circuits by nodal analysis and checks the operating loss. No physical system was measured.

| Policy and stage | Decided | Correct | Failures found | Wrong pass | Cost |
|:--|--:|--:|--:|--:|--:|
| Single fit, pilot | 48 | 19 | 1 | 29 | 0 |
| Coarse grid, pilot | 35 | 20 | 2 | 15 | 0 |
| Full envelope, pilot | 12 | 8 | 0 | 4 | 0 |
| No resonance, final | 36 | 18 | 0 | 18 | 0 |
| Full envelope, final | 40 | 36 | 18 | 4 | 338 |
| Fixed pair, final | 40 | 36 | 18 | 4 | 348 |
| Random order, final | 22 | 18 | 8 | 4 | 251 |
| Passivity only, final | 48 | 48 | 30 | 0 | 513 |

### The dangerous cases

Of 30 breaches, twelve escaped the bounded policy. All four wrong releases came from sharp resonances with the extra pilot readings. Extra evidence can exclude the right answer under a wrong model. The other eight were inconsistent. The fixed and planned bounded policies made identical decisions on each case. Direct testing under passivity alone bought both loaded readings 39 times and one reading nine times.

The preliminary plan called 32 designs nominal. The independent ladder conversion found a 73.36 kHz pole on board 12 above the 60 kHz cap. All forecasts remain unchanged. Of the 31 designs with explicit in-range representations, both full and fixed policies got all 31 correct at a total of 241 credits each. The checked split is a correction to the planned grouping.

## 32  What was checked independently?

The trusted kernel reconstructs the problem, checks feasible masses and polynomial bounds, solves the finite price cover and recomputes the results. Its Python standard-library path imports neither SciPy nor ngspice. A digest alone cannot establish that a design was the one intended. External callers should pin all four inputs.

### Computational scope

![Solver and checker costs at increasing order](../assets/scaling.svg)

On 24 tones the aligned search used 0.775 CPU seconds and the checker 0.209. Five intervals took 19.69 CPU seconds and left the case unresolved. Each value is a three-run median with polynomial caches cleared. The starting grid had one site per tone or six sites. Q was 40 through 20 tones and 48 for 24 tones.

The synthetic panel used 4,484 receipt linear programs (LPs), 96 grid LPs and 1,728 nonnegative least-squares fits. The battery study used 2,417 receipt LPs, 147 action-feature LPs, 1,120 training LPs and 3,312 fits. The initial report omitted control fits and the 96 grid solves. Independent review caught the omission. We counted the missing calls in a rerun. Measurement caps and a common feature computation were shared. No equality of elapsed time or total floating operations is claimed.

### Separate checks

The shipped data include 172 battery and 277 board solver receipts, two registered source snapshots and frozen forecasts. The nodal reconstruction differs from the simulated impedances by less than 0.00000001 mΩ. Only the floating cross-checks use numerical tolerances. A fresh same-family review reproduced the scores and flagged limitations. This is not external replication.

Lean 4 checks the policy argument, the five-price rational contact model, finite-support duality, perturbation bounds, shunt rule and selected pulse results. General nonnegative measures use positivity and linearity of integration. The polynomial routines, physical realization proof, actual component behavior and Python-to-theorem correspondence are outside the mechanization.

## 33  A pass that did not survive another reading

One case from Section 31 illustrates the release semantics. The design is evaluated at its operating tones. A prior on source structure restricts how large a hidden contribution can be. The original certificate verifies a loss threshold inside that assumption. The held-out circuit contains a mode the assumption excludes.

![The paid measurements reverse the original answer](../assets/escape.svg)

Removing the unsupported restriction makes the upper loss unbounded at the pilot. The first direct sweep costs five credits. The restricted family becomes inconsistent while the passive alternative still admits both decisions. A second sweep brings the total to twelve. Now even the lower endpoint exceeds the allowed 230 mW. The independent circuit result is 241.68 mW. The certificate proves a violation under the remaining assumptions about excitation and measurement error.

### A different meaning of counterexample

Before buying the observations, a compatible violating circuit refutes the claim that the evidence establishes compliance. It does not establish a violation by the particular hidden unit. After both readings, every admissible passive explanation fails. The distinction matters to a design agent deciding whether to revise a product or buy another measurement.

This example was selected after scoring the simulated panel. The extra experiment sequence is a regression check. It cannot be used as another held-out success. A new apparatus must be evaluated with its own operating condition and error budget.

## 34  Does the search advantage survive a shift?

The previous result suggests seeding the optimizer at frequencies that carry load. That is a particularly favorable strategy on the octave construction. We tried to break the effect in two post-score studies. The truth criterion is an analytically known opposing pair. Every returned pair must also pass the same continuous-domain checker.

### Irregular frequencies

We sampled adjacent frequency ratios from 2.00 to 2.30, with three layouts at each size. Every method received n initial locations and eight rounds per objective. A rounding regression added one location to every method on five layouts. We kept the original records, corrected the endpoints and regenerated those fifteen assignments. The table gives successful pairs out of three and median solver CPU milliseconds across all runs, including unsuccessful searches.

| Tones | Geometric | Uniform | Workload |
|:--|:--|:--|:--|
| 6 | 3 at 170 ms | 3 at 183 ms | 3 at 21 ms |
| 8 | 3 at 689 ms | 3 at 608 ms | 3 at 32 ms |
| 10 | 2 at 1792 ms | 0 at 2448 ms | 3 at 48 ms |
| 12 | 0 at 4655 ms | 0 at 5972 ms | 3 at 123 ms |
| 16 | 0 at 31931 ms | 0 at 29826 ms | 3 at 1218 ms |

Geometric and uniform search used 208 and 164 LP calls. Workload used 30. When both methods found a pair, median time ratios relative to workload were 20.63 for geometric on eight cases and 13.38 for uniform on six. This comparison discards harder failures and has one timing per assignment.

### Deliberately moving the poles

A follow-up selected the favorable eight-tone size, ten new layouts, wider bands and ten starting locations. In a second regime centers moved by 0.40 to 0.49 percent and the component error tightened to 0.15 mΩ. A phase heuristic inverts Im Z / Re Z for one isolated resonator. Other modes can bias that estimate.

On broad evidence, geometric, uniform, workload and phase recovered 2, 4, 10 and 10 pairs. With detuning they recovered 0, 0, 5 and 10. The phase advantage over workload on the five common shifted successes was 1.70 by median time ratio. No speed comparison met the follow-up requirement of tenfold on at least eight common successes. A useful search heuristic survived this stress. A general tenfold result did not.

## 35  How soon could a pulse reveal a violation?

The impedance target is a derived quantity. To test the same verification idea against a voltage actually observed later, we used a separate class of positive responses. It requires no fixed number of polarization modes. Pulse fitting and voltage-constrained power estimation have a substantial prior literature [17,18].

For a constant current applied at rest, let D_k denote intrinsic voltage drop at multiples of a nominal interval Δ. Let x be the fraction of one mode retained after one interval. Change the mass variable so that a unit atom contributes a unit drop at the pilot.

> h_k(x) = 1 + x + ... + x^(k−1)   on 0 ≤ x ≤ 1
> D_k = ∫ h_k(x) dν(x)   for any finite positive measure ν

Resistance occurs at x = 0. A ramp occurs at x = 1. Every other atom is a parallel RC section with time constant −Δ / log x. Place sections in series. The increments form a Hausdorff moment sequence [19]. This physical model excludes unknown initial polarization and sufficiently strong thermal or nonlinear effects. A declared error per drop must enclose every residual.

### One extra reading

A pilot constrains total mass between L and H. Let b be the drop budget at N. A clear pass means recorded drop at most b − g, a clear failure at least b + g. With endpoint radius e below g, the corresponding intrinsic constraints are D_N ≤ P = b − g + e and D_N ≥ F = b + g − e. Suppose both classes exist.

For a permitted time j between 1 and N the largest possible pass drop p and smallest possible failure drop q are

> p = P if P ≤ H. Otherwise p = H h_j(x) where h_N(x) = P/H.
> q = max { L, jF/N, L + (j−1)(F−L)/(N−1) }.

Indeed h_j as a function of h_N is concave. The ratio of their derivatives decreases because the extra terms in the denominator have higher powers. A tangent proves the first upper bound and a single mode attains it. The chord between retentions zero and one proves the third lower bound. Instantaneous and ramp modes attain the maximum of the three lower bounds together.

Choose the cheapest time with q − p strictly greater than twice its reading error. Otherwise shared reports exist, mixing a pass toward the minimum if needed. This solves a guarded separation question. The unguarded decision requires a separate interval proof.

## 36  A policy can solve the wrong question

Kollmeyer's published cell logs [20] have 126 warm pulses for development and 137 colder starts. We fixed the choices using the pilot before reading paid rows, then fixed predictions before scoring the nominal 8 s voltage. All files were already public. The assessment uses one cell at three temperatures, confounded with chronology. Of 25 pulses ending early, nine lack a pilot. Keep all starts in the denominator and mark these targets unavailable.

![Recorded early and later voltages on one cell](../assets/pulses.svg)

The limit is 3.2 V. The guard is 100 mV. Assume a 5 mV residual per drop, including the reference, timing, sensor and model. Each policy sees the same pilot at nominal 0.5 s. One later reading can be bought at 1, 2, 4 or 6 s. Price is elapsed half-seconds beyond the pilot. No action can use the endpoint.

| Policy | Correct | Missed | Reads | Price |
|:--|--:|--:|--:|--:|
| Pilot only | 42 | 13 | 0 | 0 |
| 1 second | 68 | 8 | 70 | 70 |
| 2 seconds | 88 | 6 | 70 | 210 |
| 6 seconds | 107 | 1 | 70 | 770 |
| Permuted actions | 82.14 | 5.57 | 47 | 433 |
| 12 neighbors | 82 | 3 | 70 | 234 |
| Guarded price | 79 | 13 | 47 | 433 |

There were no incorrect decisions on the 112 observed endpoints, which included 55 violations. Sixteen nominal failure decisions were censored. The permutation control preserves purchases within temperature in expectation. All 13 misses of the guarded policy came from skipping a reading after **a comfortable pass was excluded**. A violation still required proof.

## 37  Repair the objective, then change the cell

The first policy stops as soon as both clear classes can no longer coexist. For detection, the correct comparison is any pass versus a failure at least g beyond the threshold. Shift the drop budget up by g/2 and halve the guard. For acceptance, shift it down by g/2 and halve the guard. Intersect the two sets of sufficient actions for a joint guarantee. A proof of either one-sided promise applies to states satisfying its margin condition. It cannot force a decision on a state in the middle.

### Retrospective repair

On the original cold records, a one-sided detection policy missed three violations for 256 wait units but made only 64 correct decisions. A fallback that tries both directions, then detection, then acceptance, then the last available sample reached 105 correct at a price of 718. It missed three. Permuting this expense among eligible pilots averaged 105.27 correct. The repair was informed by the errors.

On the 47 cases with a reading bought by the original policy, interval-midpoint mean absolute error fell from 2495.47 to 16.83 mV. That ratio is misleading. The initial bound allowed unboundedly long time constants and constant drift over the window. Simply retaining the pilot voltage gave 62.53 mV mean error. Fitting one relaxation to the same purchased reading gave 10.03 mV. A broad conditional interval can be sound under its assumptions and give an unhelpful point estimate.

### A different test article

We specified the revision before inspecting the pulse voltages on another published cell, a Nissan Leaf pouch cell [21]. Ten discharge pulses per temperature at 10, 25 and 40 °C supply 30 native 8 s endpoints. All passed the original floor. Six pilots sufficed on their own. Querying at 1 s resolved the other 24 for 24 wait units. The fallback needed 256. The fixed check was more than ten times cheaper on this case.

| Rule | Correct at 3.2 V | Price | Average correct across floors |
|:--|--:|--:|--:|
| 1 second | 30 | 24 | 25.46 |
| 6 seconds | 30 | 264 | 29.15 |
| Trained | 30 | 264 | 29.00 |
| Fallback | 30 | 256 | 28.77 |

The last column averages 13 limits from 3.0 to 4.2 V on exactly the same 30 pulses. It is a sensitivity analysis. A new set of independent devices is needed for generalization.

## 38  What a continuous sensor cannot see

Change the permission. A hypothetical monitor can poll at any real time after the pilot. A lower bound now has to defeat every possible sampling schedule. Conversely, an upper bound must cover infinitely many possible relaxation mixtures. We certify the two sides differently.

![Two independently simulated RC responses](../assets/stream.svg)

### A lower bound over time

The positive relaxation response is increasing and concave for positive time. Suppose two feasible drops A and B attain the opposite margins. On each fine time cell i parameterized by 0 ≤ u ≤ 1, extend the next secant of A backwards and interpolate the chord of B.

> A(i+u) ≤ (1−u)(2A_(i+1) − A_(i+2)) + u A_(i+1)
> B(i+u) ≥ (1−u)B_i + u B_(i+1)

Subtract and check the affine difference at its endpoints, then swap A and B. If both are below twice the sensor error throughout, the midpoint report is admissible for both responses at every later instant in the window. Use the given common pilot at its instant. Even a continuously observing policy can be forced to see this same transcript. This needs independently admissible error choices over time.

A fine time grid supplies knots for the two physical witnesses. Directed integer recurrences enclose them. The inequalities cover everything between knots. In the constructed example the allowed 5 mV target discrepancies complete the nominal 190 mV split to the two 100 mV margins. ngspice agreed with the nominal circuits within 0.00008 mV at saved samples. The inter-sample proof is analytical. Extrapolation limits for related positive exponential families are established [22].

## 39  A separation proof becomes a readout

For the upper certificate, choose a finite set of rational sample times. Normalize each relaxation by its first subinterval drop. Its mass is at most the pilot upper bound. The kernels are polynomials again. Form a pair feasibility problem with opposite endpoint margins and a shared-report inequality in each direction for each tap.

The difference between the two multipliers on each tap gives a signed weight. Collect the remaining dual terms separately for each endpoint class. Charge the reading error times the absolute sum of weights to each side. A strictly negative joint certificate gives two disjoint score bounds, since the absolute difference of two nonnegative prices is no greater than their sum. Thus an arithmetic expression in reported voltages can replace the optimizer at run time.

![Timing bounds by pilot](../assets/latency.svg)

### Clocked versus continuous

All 55 cold pilots admitting both strong classes received a continuous timing bracket. The median width is 70.3125 ms and the maximum 125 ms. A finite filter finishes sooner than the original single-read choice in 46 of the 47 directly comparable cases. The new permissions allow additional samples and times. All eight original single-read impossibilities have a filter by 6 s.

On the nominal half-second clock the earliest tick is proved in all 55 cases. A common response on every earlier tick rules out any faster adaptive policy. At the chosen tick, opposing pairs defeat every smaller fixed set of observations. Six filters need one sample, 44 need two and five need three. Median deadline was 4 s. Count optimality refers to fixed schedules.

These 55 pilots were selected by the two-sided criterion. Every observed endpoint in that subset passed, with 42 clear passes. Replaying 109 original intermediate rows gave 45 correct zero-margin decisions and ten abstentions. It yielded no test of failure sensitivity.

## 40  How much does quantization cost?

An analog inequality can become invalid when implemented on a finite alphabet. Suppose each post-pilot voltage is reported as an integer code from 0 through 5000 with 1 mV per step. Keep the original 5 mV reported drop radius and add half a step for quantization. Reference and pilot stay fixed. Clipping is excluded. The result applies only to this instrument model.

### Compile and challenge

Try signed dyadic coefficients with up to 30 fractional bits. Bound the error of each term at all four corners of its rectangle of possible codes and rounding errors. Add the resulting bounds and check the first forbidden integer on each side of the threshold. Bound the sum of absolute accumulator contributions for all prefixes. Each accepted C99 header rejects the wrong reference, pilot, indices and out-of-range codes. The device must still supply valid inputs.

Only 34 of the 55 original filters retained a certificate at 1 mV. A conversion failure says nothing about alternative filters. A second search found nine replacements at the same time and proved nine delays. Three one-tick brackets remained.

### Use the sensor alphabet

If two worlds have a common integer word on every earlier tick, no policy using those codes can decide in time. If the shared reports are fractional, branch on the allowed integer ranges. At each node keep a real relaxation of that smaller box. A negative dual certificate rules out all remaining shared reports and supplies a leaf classifier. Otherwise a feasible pair can identify a fractional coordinate on which to split.

This builds on established quantized set membership and disjunctive proof techniques [23–25]. On two of the three remaining cases a longer search found actual common integer words. On the third a five-leaf tree recovered the original deadline. The final cost of 1 mV quantization is **one additional half-second on 11 of 55 questions**. The other 44 need no extra time. All 55 deadlines have matched upper and lower proofs.

We compiled each set of readouts on a host CPU at two optimization levels. We compared 137,384 inputs for the initial conversions, 136,425 for replanned filters and 2,640 for the tree with separate integer expectations. The sets overlap. The tests establish neither real-time execution nor correctness of an installed sensor. The next result shows how a proof can simplify a generated circuit monitor.

## 41  One comparison replaces a decision tree

For the pilot labeled tn10-p13, the reference was 4029.57 mV and the early voltage 3352.58 mV. A common fractional transcript exists at 2.5 s, even with the intermediate taps. The five-leaf program checks the ranges of four codes. Its decisions use only a at 1 s and b at 2.5 s. One comparison on the same two signals suffices. It can give a different verdict between the margins.

![Integer score separating the two margins](../assets/lattice.svg)

**Proposition.** At 8 s, every clear pass gives 2b − a ≥ 3256 and every clear failure gives 2b − a ≤ 3255. The coefficient pair uniquely minimizes the sum of absolute weights among integer affine rules on these two codes, oriented toward a pass.

For a pass, the total mass is at least 671.99 and D_16 ≤ 734.57. A polynomial bound on each mode gives 10000(2h_5 − h_2) ≤ 13751h_16 − 3751h_1. Expand the difference divided by x in nonnegative Bernstein bases on both halves of [0,1]. Integration and reading errors give a score at least 3255.026242. Round up.

For a failure use the chords of the concave step. They imply b ≤ 3295.7254 and 14b − 11a ≤ 9452.5. Round each down, multiply the first by eight and add. Thus 11(2b − a) ≤ 35812. The two pass words (3332,3294) and (3336,3296) and failure word (3335,3295) force any oriented integer score ia + jb to have i ≤ −1 and j ≥ 2.

Lean checks the inequalities, lifting to finite rational networks, the three witnesses and minimality. Separate receipts establish time and sample count. Both builds of the C header agreed on all 25,010,001 pairs. The recorded score was 3281 and the endpoint 3272.16 mV. A clear failure was excluded. The interval proof left the original floor undecided. At an admissible intermediate outcome of 3175.88 mV, the code word (3345, 3329, 3317, 3300) produces opposite exclusions. Neither program can authorize release.

## 42  When two readings cannot buy more than one

A useful alternative to selecting a relaxation spectrum is to retain only an increasing concave drop starting at zero. This class allows entire plateaus and changing slopes. It includes positive mixtures of saturating responses. It is a shape assumption, separate from passivity of an arbitrary network. Related shape-constrained fitting and inference are well established [28].

Take prior observations with lower and upper values l_i and u_i at increasing times t_i including the exact origin. For feasible history the least response at horizon N is the greatest prior lower value. The largest is the minimum over i < j of

> [(N − t_i) u_j − (N − t_j) l_i] / (t_j − t_i).

Concavity forces each upper inequality. To attain any endpoint between the bounds, append it to the lower observations and take their least increasing concave majorant. All historical upper boxes are respected because the old lower chords already fit and the added ones obey the displayed inequalities. Thus two readings always suffice to prove a passing ceiling and one can prove a failure. A short contradiction uses an order pair or a lower chord above an intermediate upper point.

### A single opponent for all inadequate sensors

Let P and F be feasible clear endpoint limits after adjusting for reporting error, P < F. Through (N, F) draw a line of slope equal to the minimum of (F − l_i)/(N − t_i). This line lies above the historical lower points. Every clear failure lies above the line after the history by the chord at a minimizing contact. Trimming any clear failure by that line gives an attaining failure. Cap this response at P to obtain a compatible passing path.

An increasing sensor sees the two clear classes separately precisely when its highest output at P is less than its lowest output on that line at its earliest possible sampling time. Otherwise this fixed pair can give a common reading. Every inadequate channel can be answered simultaneously under independent report bounds. A deterministic adaptive plan therefore has exactly the price of the cheapest separating observation, even with different code widths or timing windows. Correlated errors, resetting and averaging need separate arguments.

## 43  The price of a failed sensor path

A single fault domain can corrupt several readings together. With k faulty groups and u additional groups allowed to omit individual replies, a successful plan needs 2k + u + 1 distinct informative groups. Take the cheapest separating channel in each eligible group, then the required number of cheapest groups. A common answer for opposite classes would require every separating reading to have been corrupted or lost in at least one world. The union can cover only 2k + u.

For the converse, answer every inadequate sensor on the common pair of Section 42. On the first informative query of each new group, silence the first u, answer as the passing curve for the next k and as the failing curve for the next k. Maintain the assignment. Each world can call the opposite k faulty. Until another group is queried both histories remain feasible. This adapts a classical coding argument [29] to different prices and an adaptive policy. Permanent outages detectable by cheap heartbeats need a different analysis.

### Streaming feasibility on a host CPU

The lower endpoint is a running maximum. The upper endpoint is an extrapolated ray supported by a lower and a later upper observation. Retain the upper hull of the lower contacts in a deque. When a new upper lies below the ray, the optimal slope decreases. Move the front to the first contact whose outgoing hull slope is no larger than the new tangent. Discard dominated contacts from the back as higher lower values arrive. Each point enters and leaves at most once.

The C99 implementation uses fixed storage and integer cross-products. Invalid input, overflow of hull capacity and evidence conflicts are distinct terminal conditions. The host test covered 38,715 streams and 164,156 updates, including all 16,807 length-five words over a seven-symbol alphabet. Two optimization levels and a separate undefined-behavior sanitizer run agreed. The counts include overlapping prefixes and repeated settings. The independent checker verifies the two contacts or a short contradiction. No real-time hardware implementation was evaluated.

## 44  Another laboratory can prefer a fixed rule

The archival objective in this experiment is to settle a recorded voltage threshold under a cost for waiting. The policy Transport uses the twelve nearest reference and pilot pairs from 121 warm Panasonic responses. It rescales development histories to the new pilot and estimates how often a single additional reading would yield a conclusive interval. The decision always uses acquired evidence alone. The loss charges one for abstention, five for a false rejection, ten for a false pass and 0.025 per index waited.

![Cost and decision counts on the two transfer archives](../assets/yieldplot.svg)

The Samsung archive [30] contributed 540 starts, with 538 observed endpoints. Transport made 507 correct decisions at 423 waits and 244 attempted readings, one unavailable. It abstained on 31, including ten of 295 violations. The learned alternative decided five more at 346 additional waits. Matched random reassignment within each file gave 464.59 expected correct decisions. One complete history contradicted the 5 mV shape boxes. A three-row certificate requires another 250 µV of common allowance. The radius was not changed.

On the separate sodium archive [31] fixed index three won among conditional rules. A point strategy with 49 relaxation fits and 31 pilot fallbacks classified all 80 correctly at 140 waits. Under the same weights its loss per start was 0.04375, compared with 0.068125 for index three. It offers no conditional enclosure. Each study has only three device labels. Zero observed wrong calls cannot establish a population error rate.

## 45  Replacing a high peak with signed pulses

A separate fixture records only the net work of an entire drive. Each current slot is triangular, starting and ending at zero. The design uses amplitudes x_j times the instrument ceiling. Translation invariance makes its work a linear functional of the aperiodic correlation vector C, where C_k is the sum of x_j x_(j-k) over valid indices. This follows by expanding the input and output pairing. Overlapping future effects can persist for the entire drive.

![Signed probes at equal peak](../assets/drive.svg)

If C(x) is a weighted sum of the probe correlations, the same weights recover work on every stationary linear response. Instrument errors contribute the sum of absolute weights times the individual error radii. An additional synchronized series change of at most D ohms adds the worst possible weighted mismatch of the **squared slot amplitudes** times κD, where κ is peak mA squared times slot ns divided by 3000.

Spectral factor reversal and complementary sign sequences are classical [32]. For this example, reversing a factor of a short signed polynomial produces a unit-peak sequence with the autocorrelation of a higher-peak one. Taking a tensor square gives a 49-slot target of peak four. Two complementary four-block words modulate the counterpart. Their cross-block terms cancel. Each new report has weight 1/8. The construction was chosen to exhibit this phenomenon. Unfamiliar profiles need not have such a counterpart.

## 46  The last echo sets an exact test price

Take a 245 pJ ceiling, a guard of 0.30 pJ, 196 slots per trial at most, and absolute error 1 + 0.001n pJ at length n. The target has squared amplitude sum 49. A 49-slot pilot is already available. Two resistors centered on the ceiling can differ from the center by 1/196 + 0.001 pJ per squared unit. Every drive can return the center report under both. Their target radius is 0.299 pJ. The two full drives of Section 45 attain it.

### Every cheaper policy loses

Reducing the denominator to 195 gives target radius 49/195 + 0.049 pJ, above the guard. Introduce an echo only at lag 195, with polarity chosen after the list of cheaper trials is known. There is at most one full trial. Its squared sum S is replaced in the fixed-error term by S minus the magnitude of the product of the first and last amplitudes. For magnitudes a,b between zero and one, a² + b² − ab is between zero and one. The effective sum is therefore between zero and 195.

No shorter trial sees the echo. Neither does the target. Scale the motion down to the guard and realize the two polarities with terminated lossless lines and positive resistance. A common answer script exists before the trial list is selected. Thus the minimum additional price is 392 slots even with adaptive experiments. A synchronized resistance change of just 1/9000 ohm instead makes the two margins touch under every allowed protocol.

### Exposure control

The restricted signed replay family has optimal radius 4.784 pJ at the same peak and duration. The 16-fold difference disappears when fixed acquisition error and total squared current are matched. Divide the two flat probes by four and assign weight two to each. Both procedures now use two 196-slot captures, each with squared sum 12.25 and error 1.196 pJ. Both radii are 4.784 pJ. With the original length-dependent error, the unrestricted radius at this cap lies between 4.052 and 4.196 pJ.

## 47  A missing length in the price curve

A replay-only fixture concatenates 16-slot copies at signed gains. Each block is silent or has magnitude between one half and one. Reset costs ten slots. With a peak factor of four and a 290 pJ ceiling, the initial lower and upper costs at a 3 pJ guard were 212 and 276.

![Exact acquisition prices on the block menu](../assets/seven.svg)

**Upper bound.** Use U = (a,b,c,0,c,−b,a) and V = (a,d,e,−f,−e,d,−a). Let a = b = 17, c = 16, d = 23, e = c + (d² − b²)/(2a), and f = (c + e)(2a + c − e)/(2d). The odd lags vanish. The final lag cancels. The other two lag sums vanish by the definitions of e and f. Normalize each word by its own peak. Give each work report weight 16 times that original peak squared divided by the combined squared norm. The radius is 2.985664 pJ to six decimal places, strictly below three.

**Lower bound.** Any cheaper list has at most two words spanning six or more active positions, counting interior silence. One long word can be defeated at its last lag. For spans six and seven use lags five and six in succession. Two spans of six need the sign lemma on the following page. The electronics are passive in every case. The matching charge is twice 112 active slots and two resets of ten slots.

## 48  What the work proof leaves open

For two length-six sign words, select two signed nonzero-lag coordinates, allowing repetition, whose sum reaches two on each word. Exhaustive calculation reduces the 64 words to 20 signatures and verifies every directed pair. To extend to real magnitudes, let S be the squared sum. Each lag product loses at most the two squared deficits from the corresponding corner. Each position occurs at most twice per lag, so the selected sum is at least 2 − 4(6 − S).

Let h be the work guard divided by 16. Changing the diagonal by h and subtracting h/4 times that sum gives a displacement between zero and 11h/2. This fits the six-block error box. Earlier short words without an echo contribute at most 5h. A separate circuit construction supplies the diagonal reserve for all cases. The long-word pairs and all remaining short words can therefore share a common transcript. Full assumptions, coefficient bounds and circuit realization are in `research/seven.md`. Three example portfolios costing 238, 228 and 234 slots admit simultaneous 287 and 293 pJ opponents. The theorem concerns price, with no minimax-radius claim for the seven-block word.

### A terminally invisible element

In the 40 mA example a linear reading supports 230.274 to 230.872 pJ. Add an odd series law zero through 10 mA and rising at 10 ohms beyond the band. Every permitted voltage history stays unchanged. For a triangular slot of normalized magnitude a greater than one, the maximum work increment per ohm is κ(a − 1)²(2a + 1)/(2a). The total increase is 17.625 pJ. The upper witness reaches 248.497 pJ, overturning the 245 pJ claim.

At that slope the largest proved uniform amplitude on a four-decimal grid is 0.9932. With no slope bound it is 0.25. The eighty numerical waveform checks exercise particular circuits. They cannot validate assumptions about a physical instrument. The charging and recovery examples at the start of this report offer a different option when the load can be rescheduled.

## 49  When the first pulse always passes

A designer verifies a voltage ceiling on a burst by measuring a step from rest. A second device has the identical response to every such step in its first slot. Yet the second device fails later in the burst. A hidden resistance can depend on the ordered history of loads.

### Keep the earlier evidence

Take the exact revised profile from Sections 2–16. Before the first above-band hold let the additional resistance be zero. Retain the earlier passive core and static convex loss. The new term therefore changes neither the initial pilot nor the single-slot measurements. For a prefix P followed by a hold of current x, let the extra mean drop in that slot be x R(P). The resistance is nonnegative, giving a dissipative contribution. It need not be small. The task remains to protect the fixed schedule.

![Three reset drives and subtraction](../assets/contrast.svg)

Apply P and a positive read current I. In a second arm apply P followed by zero. In a third use zeros followed by I. All start at the same reset state. Subtract the final means of the two control arms from that of the combined arm. Stationarity cancels the linear tail and the static read. The observation is I R(P) within a declared absolute contrast error e. Only that difference enters the inference. Each purchase costs three trajectories.

Exact holds and independently justified bounds for alignment, offsets, repeatability and integration are essential. An operating-point change within the read can invalidate proportionality. A fixture must protect all three trajectories even when the proposed design is unsafe. Fork never issues device commands.

## 50  An unknown distribution of recovery times

Consider a first family of additional resistances. At each slot a state changes from z to r z + d(x) with retention r between a and b in [0,1]. The stress increment is d(x) = max(0, x² − C²), where C is the old linear limit. Read the state immediately before a new hold. The contribution of the latest conditioning slot has weight one.

> p(P,r) = d(last) + r d(previous) + r² d(two earlier) + …
> s(P) = ∫ p(P,r) dμ(r)       and       R(P) = F(s(P)).

Here μ is a common unknown probability measure over retentions. F is a common continuous nonnegative nondecreasing function, zero at zero. It has no finite upper slope constraint. Its scale absorbs any positive overall normalization. A finite alternative is an executable bank of scalar recursions followed by linear mixing and affine interpolation. This is a delayed loss hypothesis inspired by decaying state models [36]. Its state need not represent junction temperature.

### Maintain a joint cold witness

Let v_t be the cold upper drop on slot t. An upper bound suffices for a pass. To exhibit a failure at that bound, require a cold system that actually attains the vector. When calibration excludes the original maximum first coefficient, replace it by the smaller slope allowed by the observations. Retain the upper later lags. Use the maximal convex instantaneous curve through the new caps, as in Sections 11–12.

Recheck the entire prior history. This includes the Toeplitz condition for the new coefficients, the common initial amplitude and all lower observation bounds. If these checks pass, the new response is a joint contact. If any fails, this implementation leaves the price unresolved. On 61 reused cold approvals the old contact remained feasible 50 times. The reduced slope produced valid contacts in the remaining 11.

### Why the old tests cannot settle this claim

Suppose a target slot has positive current and positive stress at some allowed retention. A concentrated measure there makes its state positive. A sufficiently steep F can then violate any finite remaining allowance. Every one-slot response from rest still has zero additional loss. This witness defeats an unlimited number of such tests, even with perfect readout.

## 51  Finite witnesses for functional uncertainty

Divide the contrast box by positive I. Denote the resistance interval by [L_i,U_i] with the lower end clipped at zero. Add the origin at state zero with both bounds zero. Reject any empty box. Equal states must receive equal resistance.

**Order lemma.** A joint continuous monotone response exists exactly when every pair with L_i > U_j has s_i > s_j. The forward implication is monotonicity. Conversely at each distinct observed state take the largest lower bound at or below it. The pairwise condition enforces every upper bound. Interpolate affinely between successive values, then hold the last value. This also proves feasibility with coincident states.

For a positive deployment current x_t let c_t = (B − v_t) / x_t. A possible failure at t adds exactly the comparisons s_t > s_j for all j with U_j ≤ c_t. Necessity is immediate. For sufficiency take the least upper bound at or above s_t. It exceeds c_t and is attainable at s_t by the same construction. If none exists choose any finite value above all lower bounds and c_t.

### Alternative theorem

Each required strict comparison is positivity of an integral of a difference polynomial D_i. Exactly one certificate exists over the reals.

> A. Some common probability measure makes ∫ D_i dμ > 0 for every i.
> B. Some nonnegative weights summing to one have Σ w_i D_i(r) ≤ 0 for every r in [a,b].

The attainable vectors of integrals form the compact convex hull of the curve D(r). If this hull misses the open positive orthant, a separating normal has nonnegative entries. Its infimum on that orthant is zero. Normalize it to obtain B. If the hull intersects the orthant, any finite convex representation gives A. These cases exclude one another. This is classical convex separation [37].

Fork checks joint consistency first. To admit a schedule it then needs exclusion certificates for every possible violating slot. A single physical violation needs only one slot, with one law and one spectrum explaining all observations. Finite games propose weights or retentions. The checker uses exact Bernstein enclosures and Sturm root counts, including interior tangencies. Failure to find a short rational proof can leave a result unresolved.

## 52  The danger of checking every mode separately

Four 3 mA holds have a 3 mV cold drop and a 3.5 mV limit. The 1 mA linear band gives the fourth slot exposure T = 8 + 8r + 8r². It dominates every earlier slot. A 1 mA read with 0.04 mV error can limit resistance to 0.08 Ω on every zero-loss reference branch. The profile tolerates 1/6 Ω.

A single 4 mA hold gives A = 15. Holding 5 then 2 mA gives B = 3 + 24r. A covers T through r = 1/2. B covers T from 1/2 through one. The two actions therefore protect every individual retention. But the protecting action changes with r.

![Gaps for pure retentions and an equal mixture](../assets/mixture.svg)

Mix equal masses at 0.1 and 0.9. Both measurements have state 15. The target state is 15.28. F can remain zero at both measurements and rise past 1/6 Ω at the target. Thus checking every pure decay gives a false assurance for the larger class.

Condition instead at 4, 4, 2 mA. This gives D = 3 + 15r + 15r². The identity 7A + 8D = 15T + 9 holds pointwise and after arbitrary mixing. At least one of A and D must cover T. D alone fails at 0.1. At prices 1, 1 and 2 for A, B and D, the minimum is three credits. The cheaper pair misses an admissible failure.

## 53  From a list to a synthesized drive

Require the verifier to serve every compatible zero-additional-loss reference for every bounded measurement error. It may refuse other reports. All passes must protect against the enlarged family.

### Listed tests

A reference can answer every query with its positive error limit e. The resulting resistance interval [0, 2e/I] contains every interval from a reference-compatible reading, after intersection with nonnegative resistance. A batch sufficient on this script is therefore sufficient for the required service. Following the same script through any adaptive strategy gives a leaf at which a release is compulsory. If that set of purchases fails the batch criterion, a compatible counterexample also explains all repeated readings. Hence the minimum worst-case price is the least sufficient batch price.

### All bounded grid histories

Now fix the read level I, its contrast error e and slot duration T. Permit every prefix of length at most L at grid spacing q and peak Kq. Price the incremental charge over all three arms. With n conditioning quanta the bill is 2T(nq + I). A decision without an experiment costs zero.

**Packing proposition.** At any fixed n, fill the latest slot to capacity before using its predecessor. At most one hold is partly filled. The resulting history simultaneously maximizes the state of every retention. First sort a pair of holds so the larger receives the larger weight. Then transfer charge from the smaller into the larger until a bound is reached. Each exchange is nondecreasing for every geometric weighting because d is increasing and convex. Repeating this operation fills the latest available slot. Leading zeros can be removed.

The property is monotone in n. Search by bisection and check the chosen drive and its immediate predecessor. The opponent for the latter has true contrast between zero and twice the error for every less expensive drive, by monotonicity. It can follow the same positive-error script as the reference regardless of the number of cheaper probes. This supplies a lower bound against adaptive policies over the entire grid.

In Figure H1 the optimum uses 16,000 pC. At retention 0.9 the less expensive 2.9 then 4 mA history reaches only 21.669 mA². The target needs 21.68 mA². A rise across that narrow gap suffices to defeat all tests costing at most 15,800 pC each.

## 54  How expensive is the new guarantee?

The six synthetic rails and 16 adapted current workloads of Sections 15–16 give 96 cases. We retain the 61 schedules qualified after simulated linear returns. The other 35 have no release to challenge. All data are already exposed. The new question concerns a fixed profile with additional delayed resistance. Each job can buy at most two of five listed contrasts with up to ten illustrative credits.

| Planning assumption | Priced | Credits | Cover all mixtures |
|---|---:|---:|---:|
| Fixed retention 0.5 | 58 | 495 | 47 |
| One unknown retention | 58 | 532 | 58 |
| Best sufficient single | 58 | 532 | 58 |
| Full mixture | 58 | 532 | 58 |

The cheaper fixed-retention prescription can leave 11 decisions exposed. Neither the mixed-mode gap of Figure H2 nor an advantage over the informed single-test rule appeared in the optima here. A separate Bernstein interval implementation checked 976 subsets across the 61 jobs and agreed with every full-model price or refusal. The computation conditions on the same cold bounds.

### Change the fixture

Allow all conditioning histories through 15 slots and 35 mA on the 1 mA grid. Read at 10 mA with a contrast error of 0.003 mV. The new fixture is a separate authorization. Three schedules still lack sufficient evidence. For the remaining 58, the minimum total charge of individually optimized constant-level pulses was 7,266,800,000 pC. Packed histories required 7,109,600,000 pC. The 47 strict improvements and 11 ties amount to about 2.16% less charge in aggregate. No tenfold advantage appears.

### Reproduce the comparisons

The price records are in `results/carryover`. Use `bench.carryover_compare` for the interval calculation. Use `bench.conditioning` for the second charge computation, including the check of the opposing states and the search over pulse length and current. Credit and charge prices answer different questions. Neither measures the operating expense of a real laboratory.

## 55  How many workload prefixes need repeating?

A single projection through a scalar mixture can be too restrictive. Consider an arbitrary repeatable additional resistance R(P), still zero after histories entirely inside the linear band. A test can reproduce an approved deployment prefix followed by a fixed probe current. All acquired observations are retained as separate bounds.

**Independent histories.** Different above-band prefixes may have unrelated resistance. Histories differing only by leading zeros from rest coincide. This family includes changes in the law after a specific sequence even when total charge and peak match.

**Ordered histories.** Write P ≤ Q when p(P,r) ≤ p(Q,r) for every allowed retention. Require only that R respects this order. Several hidden states may interact through an arbitrary coordinatewise nondecreasing function. One unknown monotone function of one fixed mixture is a special case. The order is a substantive physical assumption.

### A finite table is sufficient

At each history x let L(x) be the greatest measured lower bound at or below x, also allowing zero. Let U(x) be the least measured upper bound at or above x, allowing infinity. Include the zero state explicitly. These bounds are nondecreasing. Feasibility is equivalent to L ≤ U, since L itself fits. If a failure is permitted at x, raise L on the upper set of x just enough to demonstrate it while keeping all acquired observations.

### Executable extension

For the independent case, use exact matching on the listed histories with a zero default. For the ordered case, select a retention witnessing each failed order comparison between the finitely many relevant histories. This finite bank reproduces their entire order.

For each higher table value at i and each lower one at j, some coordinate of i is larger. Use an increasing ramp on that coordinate from zero at j to one at i, clipped at both ends. For each i take the minimum of its ramps and multiply by its table value. Use the constant value if there are no ramps. Take the maximum across i. At each recorded site its own term is exact, higher terms vanish and lower ones cannot exceed it. This continuous monotone interaction realizes the counterexample on a finite bank of states. The origin fixes zero at rest.

## 56  The minimum count against adaptive testing

Write b_j for the loss allowance on each positive slot of the revised job. Let a reference use at most fraction f of every allowance. All compatible references in this stricter class must be served under every permitted error. Every release must still protect all consistent systems under the original ceiling. Check that the class is inhabited before demanding service.

At a query site i let V(i) be the lesser of U(i) and all f b_j for target histories j at or above i. Check that L ≤ V. V is itself an admissible reference after replacing any infinite values outside the queries with a sufficiently large common value. Each eligible query site is also a target, so its V is finite.

### Coverage theorem

Remove the targets already protected by U. A test at i covers a remaining j exactly under these two inequalities.

> j ≤ i in the history order.                V(i) + 2e/I ≤ b_j.

The least possible worst-case number of matched experiments equals the minimum number of these sets covering all remaining targets. For the upper bound, any measurement admitting a reference puts the resistance at i below the displayed allowance. Monotonicity transfers it to j. If no compatible model survives, stop and inspect the premises.

For the lower bound use one common report I V(i) + e at every chosen site. On this branch every admissible strategy must issue a passing decision. If any j remains uncovered, the previous and newly purchased upper bounds above it all strictly exceed b_j. Raise V on its principal upper set to a common level strictly between b_j and those upper bounds, retaining larger values elsewhere. This new response breaches the ceiling and matches the same reports. The strategy fails. Repeating the same acquisition cannot help on this branch.

### Check the count

A proposed cover proves sufficiency. For a lower bound choose a remaining target. Every cover includes an action that handles it. For each such action the verifier checks a smaller bound after removing all the targets that action supplies. Subproblems with identical remaining targets share a single proof node. The checker never takes a search timeout as a count lower bound.

## 57  Could a favorable result still help?

The service theorem can leave a difficult case open. For example, a less demanding guarantee can be met by measuring a history whose response dominates two targets. An unexpectedly high reading there can make a direct measurement of one target worthwhile. The operator must explicitly allow any further purchases.

### A second exact question

Remove the already purchased slots. What is the least number of extra tests on any consistent path that could yield a justified release? For a new measurement at i, replace the expression V(i) + 2e/I in the coverage theorem by L(i). Use the same relation j ≤ i and the original allowance b_j.

Any future report must be compatible with some response whose value at i is at least L(i). It cannot force an upper bound below L(i). Thus the new sets include every target any successful continuation could cover. For sufficiency, take the common feasible response L and reports I L(i) − e. These measurements attain all the proposed upper bounds at once. Apply monotone transfer. The minimum cover cardinality is therefore both a lower bound and an attainable best case.

### What the operator sees

A pending result records the lower bound, hypothetical favorable outcomes and one authorized measurement proposal. Actual returns remain mandatory and are checked against the original files. After a paid reading, remove that action and repeat the calculation. If no available continuation could suffice, leave the physical claim open and give a counterexample. An already unavoidable violation on the compatible upper cold response also stops the search.

The experiment may be affordable in the best case and still end in a refusal. This count has no probability interpretation. It does not minimize expected expense or guarantee that the actual device will pass. The additional attempts share the original matched-stage budget. They are distinct from the worst-case minimum needed for reference service.

The software exposes these choices through `fork revisit`. Setting `try_remaining` is an explicit operator decision. The synthetic fixture files specify all permissions. A new physical campaign must establish its own history order, calibration, trajectory permissions and stopping rules.

## 58  Recovery after a failed qualification

In simulation add two decays with retentions 0.1 and 0.9 to each of the 61 frozen schedules. Their mean state S gives resistance (S − 2200)/10000 clipped to [0,0.25] Ω. Increments use the squared mA value above the 10 mA band. Each hold lasts 200 µs. Compute all three arms separately before subtracting final means. Contrast readouts are rounded to nine decimal places. No random noise is added.

Twenty-seven frozen profiles exceed 17 mV. The listed tests verify six and withhold 55, including 28 that actually meet the limit. In the cold control the same tests verify 58, with three passing profiles withheld. The first stage uses 58 contrasts or 174 simulated trajectories on each branch.

![Contrast and release counts for the 55 refusals](../assets/recovery.svg)

On the 55 delayed refusals we added a grant of up to 15 matched contrasts per job. The reference fraction was 0.5. The ordered service plan recovered 20 of the 28 passing profiles in 80 contrasts. Independent matching recovered 22 in 315. Inspecting the missed cases motivated the optional continuation. With it, both approaches recovered the same 23, using 336 and 1,026 trajectories respectively. All 27 violations remained withheld. Five passing schedules still lacked a release.

A service plan stopped early if it used fewer contrasts than its finite guaranteed count. This happened 17 times in the ordered case and 27 times under independent histories. On all 61 ordered cases, six were already justified without buying anything, 49 had positive prices and six lacked a guarantee.

This is post hoc policy development. The tighter order supplies extra physical information. Figure H3 counts the additional experiments only. Including stage one, the two policies used 170 and 400 contrasts. The inputs repeat loads and circuits. These are paired software checks without a claim of independent sampling or laboratory savings.

## 59  Export two executable responses

A compact example preserves an important distinction. The selected meter tests can guarantee a decision for the stipulated reference class. A later reading can exclude that class and leave an actual disagreement. The correct response is to retain both explanations and confront them with another permitted history.

![Contrasts, two permitted predictions and the next observation](../assets/counterexample.svg)

Both responses in Figure H4 have retention 0.9. At a state of 15 both give zero excess. At 28.65 their resistances are 1.61 and 1.69 Ω. With the 1 mA read those values are the two ends of the paid meter interval. The four-slot job reaches intermediate states 15.2 and 21.68. One resistance remains zero there. The other has risen to 1.69 Ω. Both can be continuous and monotone. The third mean drop differs by 5.07 mV.

### What the export preserves

The checker recompiles the pair from the trusted job, prior approval, original readings and current decision. It checks each resistance against the applicable intervals and verifies the failing trajectory exactly. The separate predictor consumes a data file using only standard Python. For ordered histories the export builds finite ramp networks from the order witnesses of Section 55. For unrelated histories it uses a finite table with a zero default.

An alternate current sequence asks what these examples would predict. It does not justify the new sequence against the entire class. A failing response can remain possible even when both exported fits happen to agree. If both already violate the limit, the export states that outcome instead of suggesting the existence of a passing system.

## 60  Where the evidence ends

The computational record supports a narrower claim than an autonomous verification system for arbitrary devices. It shows that a constrained engineering problem can return an independently replayable reason for a release, a blocker or a measurement expense. In some cases a different interconnection removes an entire source assumption at one tone.

### Threats to interpretation

The one-port proxy assumes the current spectrum and operating condition are preserved. An active regulator, injection-level dependence, shared calibration error or drift can invalidate the result. Excluding lossless or high-Q alternatives is an empirical responsibility. The impedance archive cannot validate loaded waveforms. The pulse studies concern indexed voltages under already recorded loads. The simulated stress set overrepresents failure modes by construction.

The selection experiments optimize different criteria. The shared verifier isolates acquisition quality but can obscure a policy that would pair better with a different estimator. A learned policy here is a small trained decision rule. It does not establish how any particular engineering agent will perform. No tenfold comparative improvement in measurement efficiency or prediction accuracy was established.

### A prospective test with a stopping condition

An independent group should own the rig, permission record and blind response. Freeze a proposed design, error budget, safe test menu, budget and previous predictor before exposing a response. Let the group decide whether to buy the advised measurement. Retain refusals, exclusions, disagreement with the recommendation and all actual costs.

After a purchased report, freeze a revised prediction before the custodian exposes an independently acquired target. Compare the error to the pre-measurement prediction on the same device and check interval width, verdict and direction of any wrong release. Record calibration and drift failures independently. In a development replay, one paid reading reduced midpoint error from 0.237 to 0.069 mW, but the improvement range included zero after allowing target error. Only an outside use that improves a real held-out prediction would count as adoption. Generalization needs repeated rigs and a controlled comparison.

**Current status.** No new hardware trials or outside adoption. The open question is whether a discrepancy envelope chosen before review can preserve useful decisions on an independent rig.

## 61  References and artifact guide

### Foundations and comparisons

[1] M. Casini, A. Garulli and A. Vicino. [On input design in conditional set membership identification](https://www3.diism.unisi.it/~casini/pdf/Automatica_2006.pdf). Automatica, 2006.

[2] C. Kreutz, A. Raue and J. Timmer. [Likelihood based observability analysis and confidence intervals for predictions of dynamic models](https://doi.org/10.1186/1752-0509-6-120). BMC Systems Biology, 2012.

[3] K. Yu. Osipenko. [Generalized adaptive versus nonadaptive recovery from noisy information](https://doi.org/10.1016/j.jco.2018.12.001). Journal of Complexity, 2019.

[4] M. Ettehad and S. Foucart. [Instances of computational optimal recovery with observation errors](https://arxiv.org/abs/2004.00192). Preprint and journal version.

[5] F. Harirchi, S. Z. Yong, E. Jacobsen and N. Ozay. [Active model discrimination with applications to fraud detection in smart buildings](https://web.eecs.umich.edu/~necmiye/pubs/HarirchiYJO_ifac17.pdf). IFAC, 2017.

[6] D. Golovin, A. Krause and D. Ray. [Near-optimal Bayesian active learning with noisy observations](https://arxiv.org/abs/1010.3091). 2010.

[7] Y. Grabovsky. [Reconstructing Stieltjes functions from their approximate values](https://arxiv.org/abs/2101.02775). 2021 preprint.

[8] V. Sovljanski, M. Paolone, S. Tant and D. P. Sainflou. [Optimizing experiments for accurate battery circuit parameter estimation](https://arxiv.org/abs/2501.06112). 2025.

[9] A. Solar-Lezama. [Program synthesis by sketching](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-176.html). UC Berkeley, 2008.

[10] T. Dreossi and colleagues. [VerifAI, formal design and analysis of AI-based systems](https://people.eecs.berkeley.edu/~sseshia/pubdir/verifai-cav19.pdf). CAV, 2019.

[11] [VIPR, verification of integer programming results](https://github.com/ambros-gleixner/VIPR). Open-source certificate checker.

[12] [Inverse Witness](https://github.com/vinsymoyya/inverse-witness). Bounded inverse-physics toolkit. See its documented linear-operator interface and finite sensor menu.

[13] [AnalogGym](https://arxiv.org/abs/2409.08534). Open testing suite for analog circuit synthesis.

[14] R. M. Foster. [A reactance theorem](https://doi.org/10.1002/j.1538-7305.1924.tb01358.x). Bell System Technical Journal, 1924.

[15] National Academy of Sciences. [Sidney Darlington](https://www.nasonline.org/wp-content/uploads/2024/06/darlington-sidney.pdf). Historical account of network synthesis.

[16] Z. Lin and colleagues. [Public BIT-EIS dataset](https://github.com/LinZK-BIT/bit-eis-vary-temperature-dataset) and [associated Journal of Energy Chemistry paper](https://doi.org/10.1016/j.jechem.2025.08.018). Numbers in this report use the supplied data under the repository's MIT license.

## 62  Pulse studies and independent checks

### Sources for the extension

[17] [Pulse-fitting for evaluating the low-frequency response of lithium-ion cells](https://www.sciencedirect.com/science/article/pii/S0378775316302270). Journal of Power Sources, 2016.

[18] [Review of equivalent-circuit state-of-power estimation for lithium-ion batteries](https://doi.org/10.3390/vehicles4010001). Vehicles, 2022.

[19] J.-G. Liu and R. L. Pego. [On generating functions of Hausdorff moment sequences](https://arxiv.org/abs/1401.8052). For classical optimization of measures see also [principal representations of moment spaces](https://eldorado.tu-dortmund.de/items/5dea18cc-4fb5-4fa6-803c-13b4ba53ac0d).

[20] P. Kollmeyer. [Panasonic 18650PF Li-ion Battery Data](https://doi.org/10.17632/wykht8y7tg.1). Mendeley Data, V1, 2018, CC BY 4.0. The five HPPC files came from [a public mirror](https://github.com/fededc88/Panasonic-18650PF-Data/tree/6d720489c9b5b95624e448d44e8e2c0e48bdacaf). We selected discharge rows, rounded voltages to microvolts and defined new decision tasks.

[21] batterysim. [Nissan Leaf cell experimental data](https://github.com/batterysim/nissan-leaf-data/tree/b2222ed14a678424c1ba4cd07b4adea38b9d08b0). Three HPPC files. Copyright 2019 batterysim, MIT license.

[22] H. J. Brown and Y. Grabovsky. [On feasibility of extrapolation of completely monotone functions](https://arxiv.org/abs/2401.15178). SIAM Journal on Mathematical Analysis, 2024.

[23] M. Casini, A. Garulli and A. Vicino. [Input design in worst-case system identification with quantized measurements](https://www3.diism.unisi.it/~casini/pdf/Automatica_2012.pdf). Automatica, 2012.

[24] M. Casini, A. Garulli and A. Vicino. [Adaptive threshold selection for set membership state estimation with quantized measurements](https://arxiv.org/abs/2311.00611). 2023 preprint.

[25] [VIPR certificate construction from black-box ILP solvers](https://drops.dagstuhl.de/storage/00lipics/lipics-vol379-cp2026/html/LIPIcs.CP.2026.52/LIPIcs.CP.2026.52.html). CP, 2026. We use a separate, specialized checker for the physical constraints.

### Reproduction

Use `python -m tools.demo` for the checkout. Restore the optional archives as in `docs/reproduce.md`. Run `python -m tools.verify_release` for the primary checks. Add `--full` to re-evaluate the archives, original pulse placements, counterfactual records and physical proofs. Add `--lean` for formal results, `--spice` for numerical circuit verification and `--native` for C tests. The compiler log records each host build separately.

The research notes give extended proofs and study plans. The results directory holds the scored tables, network decks and forecast locks. See `docs/protocol.md` for the independent pilot and `docs/monitor.md` for the deployment boundary.

## 63  Additional sources and scope

### Passivity and measurement design

[26] L. Vandenberghe. [Semidefinite programming and experiment design](https://archive.birs.ca/files/2017/17w5007/files/vandenberghe.pdf). See also [the partial trigonometric moment problem](https://perso.uclouvain.be/paul.vandooren/publications/DelsarteGKV83.pdf) and [LTI multiport passivity](https://stanford.edu/~boyd/papers/pdf/LTI_N_port.pdf).

[27] xaver-zak. [OpenThread Sleepy End Device power consumption dataset](https://github.com/xaver-zak/openthread-sleepy-device-power-consumption/tree/a3daa2934e9096a821c4158ce92ae907c8236561/power_profiler_kit_II). Four PPK2 exports, CC BY-SA 4.0. Figures D and M3 and the associated derived load tables share that license.

[28] D. Durfee, Y. Gao, A. B. Rao and S. Wild. [Efficient second-order shape-constrained function fitting](https://arxiv.org/abs/1905.02149). See also T. Cai, M. Low and Y. Xia on [adaptive confidence intervals under shape constraints](https://arxiv.org/abs/1305.5673).

[29] H. Fawzi, P. Tabuada and S. Diggavi. [Secure estimation and control for cyber-physical systems under adversarial attacks](https://arxiv.org/abs/1205.5073).

### Two independent archives for transfer

[30] ARTS-Laboratory. [Electrothermal and mechanical characterization of Samsung 30Q cells](https://github.com/ARTS-Laboratory/Dataset-electro-thermal-mechanical-characterization-for-Samsung-30Q/tree/aa8953e02d925a3308d1690ffb7c123a46b23206/data/HPPC/dataset-2). Adapted voltage records and corresponding tabulation in Figure E, CC BY-SA 4.0. Sources, modifications and terms accompany the artifact.

[31] MaxMax-embedded. [Hakadi sodium-ion 18650 measurements](https://github.com/MaxMax-embedded/hakadi_soidum_ion_18650/tree/a13c42d6191927a813bdb9e4ea525579c1c8a130/Measurement_Data/HPPC_Test). Eight HPPC records, CC0.

### Related design results

[32] M. Golay. [Complementary series](https://doi.org/10.1109/TIT.1961.1057620), 1961. See [FIR design by spectral factorization](https://web.stanford.edu/~boyd/papers/magdes.html), [root flipping for low-peak waveforms](https://pmc.ncbi.nlm.nih.gov/articles/PMC4546574/) and [input synthesis with amplitude constraints](https://www.sciencedirect.com/science/article/pii/S000510981100478X).

[33] Related work addresses [worst-case droop with a known network](https://iris.polito.it/handle/11583/2989144), [clock-skew scheduling](https://ieeexplore.ieee.org/document/996772/), [avoiding correlated voltage emergencies](https://ieeexplore.ieee.org/abstract/document/6733344), [hypothesis testing by convex optimization](https://arxiv.org/abs/1311.6765) and [optimal recovery with observation errors](https://epubs.siam.org/doi/10.1137/20M1328476).

[34] D. Golovin and A. Krause. [Adaptive submodularity](https://arxiv.org/abs/1003.3967). For bounded observations in nonlinear identification see M. Milanese and C. Novara, [Set Membership identification of nonlinear systems](https://www.sciencedirect.com/science/article/pii/S0005109804000470).

[35] Z. Yang and L. Xie. [Frequency-selective Vandermonde decomposition of Toeplitz matrices](https://arxiv.org/abs/1605.02431). The finite completion test in the software also admits histories whose truncated cosine density becomes negative.

The manuscript makes no priority claim. The research artifact includes precise propositions, source transformations, plans, executable experiments, formal scope and negative results. Internal same-family semantic reviews remain provisional. A proof of a conditional result is distinct from external validation.

## 64  History experiments and reproducibility

### Precedents

[36] [Nexperia's diode application handbook](https://assets.nexperia.com/documents/brochure/Nexperia_document_book_DiodeApplicationHandbook_2022.pdf#page=62) describes compact thermal networks. Dynamic on-resistance measurements with [double-pulse testing](https://doi.org/10.3390/electronics10101202) illustrate the importance of conditioning. See also [paired-pulse system identification](https://doi.org/10.1016/j.mbs.2009.11.010). The delayed electrical response in Sections 49–59 is a restricted constitutive model with no fitted thermal units.

[37] M. Sion. [On general minimax theorems](https://msp.org/pjm/1958/8-1/pjm-v8-n1-p14-p.pdf), 1958. K. Pelckmans. [MINLIP for the Identification of Monotone Wiener Systems](https://arxiv.org/abs/1006.4832), 2010. See also [design of experiments for nonlinear system identification](https://www.sciencedirect.com/science/article/abs/pii/S000510982030234X). Separation, order constraints, exchange arguments and set cover are established techniques. The research question is how much evidence a specific design requires when the underlying mechanism is allowed to vary.

### Replay and proof scope

Run `python3 -B -S -m tools.carryover_cases` from the [source repository](https://github.com/nazeeh111/Fork). The small examples replay stored decisions. A separate implementation in `bench.history_reference` imports no Fork code. It starts with the cold response bounds, builds interval order relations, checks contrast values against rational dynamics, enumerates minimum test counts and reconstructs release eligibility. This uses the same project and cases. External replication is still needed.

The longer replay in `tools.verify_release --full` checks the individual physical counterexamples, price records, optional decision paths and paid measurements. The Lean files Carryover, Packing and History cover finite observation order, exclusion by averaging, scalar mixture identities, a two-hold exchange, matched coverage and a monotone failing alternative. The nonlinear port interpretation, real separation argument, control implementation and measurement conditions remain outside those formal statements.

The new comparisons reuse the current profiles described in [27]. Their tabulations and Figure H3 retain CC BY-SA 4.0. The prices depend on the declared contract. No safe operating range of any particular hardware is certified.

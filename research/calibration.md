# How far beyond a familiar load must the lab test?

[One-command example](../docs/trace.md) · [Executable proof](../fork/calibration.py) · [Inverse search](../fork/calibration_search.py) · [Lean lemmas](../proofs/Calibration.lean)

Suppose an engineer has a family of machines that agree on all existing measurements. A new workload exceeds the measured current range. The engineer may defer work for a few clock cycles, without dropping charge or starting early. Buying a test at the original peak may be impractical. Testing only in the known range cannot rule out a new mechanism. What is the **minimum peak command** that lets an engineer qualify the job whenever the original linear model was adequate?

There is a subtlety in this question. A policy allowed to refuse every job needs no experiment at all. We require both soundness across a larger class and acceptance for an explicit smaller class. The larger class can contain systems for which no permissible schedule works. We cannot demand that every measurement lead to a release.

The [multi-instrument extension](menu.md) prices combinations of reset actions with bounded errors in both measured channels. That result has a narrower action space.\n\n## 1. Contract and outcome

Let $a_i$ be nonnegative work arriving in slot $i$. One unit consumes $q$ mA for that slot and represents $qT$ pC when $T$ is in ns. Use integer arrivals and commands. A unit may be deferred by up to $d$ slots, with a final completion slot $J$. No work may be discarded or advanced. The horizon may include an idle tail after $J$. All current is incremental. The schedule is open loop and the electrical dynamics do not change when work moves. The conversion from jobs to charge is an engineering assumption, not a general claim about processors.

Let $\mathcal H$ consist of all compatible stationary passive cores in the [trace contract](trace.md). Suppose one actual member $h^+$ attains a simultaneous componentwise upper bound through the horizon, with
$$
h^+_0>0,\qquad h^+_0\ge h^+_1\ge\dots\ge h^+_{n-1}\ge0 .
$$

This is a condition on the **upper witness**. Other compatible cores need not have decreasing or even positive coefficients after the first. The checker demands a physical realization and an explicit measured upper contact for every coefficient. A completed impulse response with nonnegative cosine density provides one route. The software also checks a lower first-coefficient contact and compatible lower witness for interpreting new readings. The generic trace solver applies more widely. The inverse price routine abstains when these contacts or the required ordering cannot be supplied.

The initial measurements all stay within $|I|\le C$. The linear-through-$C$ assumption must be justified independently. Add a series voltage law $\phi$ which is zero on this band, convex nondecreasing and nonnegative on the positive half-axis. Negative current has the odd extension. There is no finite prior on the slope above $C$. This includes a switched resistance that appears only above the test range. It excludes hidden state, dynamic foldback and arbitrary hysteresis in this **added** term. The unknown linear core can still have memory.

Commands have a peak cost $A$. For a commanded current $u$, actual current $s$ satisfies $|s-u|\le\delta$ and is read back exactly. Voltage error may be anywhere in $[-e,e]$ per slot. All tested and deployed signals obey the same slot convention. In particular there is no sub-slot side channel for witnessing the onset of the nonlinear term.

A valid policy must satisfy the following conditions.

1. If it issues a schedule, every compatible enlarged model must meet the slot-average drop ceiling $B$ on that schedule through the whole horizon.
2. For every compatible **linear-only** core and every allowed delivery and voltage error, it must issue some feasible schedule by the deadline.

A better characterization of actual calibration readback can change the price. Without the second condition abstention is optimal. If the instrument cannot enforce a safe limit for an unknown element, exclude the action. Mathematical certification never authorizes energizing a device.

## 2. Minimum peak theorem

For a proposed grid schedule $x$ in mA let $v_j(x)=\sum_{i\le j}h^+_{j-i}x_i$. First require $v_j(x)\le B$ for every $j$. An exposure $b>C$ is sufficient for $x$ if and only if
$$
x_j\le b,\qquad
v_j(x)+\frac{2e}{b-C}(x_j-C)_+\le B\quad\text{for every }j. \tag{1}
$$

A feasible schedule using only currents up to $C$ needs no test. Otherwise let $b_*$ be the smallest $b$ satisfying (1) for any allowed schedule. If none exists there is no finite solution. In the continuous command model, the minimum required peak is $A_*=b_*+\delta$. For a command grid round this **up** to its next permitted multiple. When a reset-and-hold at that amplitude is authorized and affordable, **one slot suffices**. The lower bound holds against any number of deterministic adaptive acquisitions. It applies even if all earlier slot voltages, all exact delivered currents, and every probe polarity can be observed. A jump restriction may prevent the matching one-slot test. The software then reports the restriction and gives no unsupported acquisition.

### Upper proof

From rest request $A_*$ or its upward rounding. Let $s\ge b_*$ be delivered. Every reference core gives $y\le h^+_0s+e$. Consider any compatible enlarged core consistent with such a measurement. At $C<x\le s$, put $w=(x-C)/(s-C)$. Convexity and the one measurement give
$$
h_0x+\phi(x)
\le (1-w)h_0 C+w(y+e)
\le h^+_0x+2ew .
$$
The second term on the right accounts for opposite errors in two worlds. At $x\le C$ the excess is zero. Every earlier current is nonnegative, so every lag contribution is bounded by its $h^+$ counterpart. Because $s\ge b_*$, (1) proves the schedule for the enlarged class. This proof uses the **same first coefficient** in the calibration slot and in the deployed waveform. Treating those errors as independent can overprice the experiment.

### Lower proof

Fix any smaller peak $A$. Put $b=\max(C,A-\delta)$. Clip each commanded magnitude to $b$ on readback. This is a permissible delivery. In both worlds use the same $h^+$ core. One world has no extra series loss. In the other take
$$
\phi(x)=\frac{2e}{b-C}(x-C)_+ + M(x-b)_+,\qquad x\ge0,
$$
omitting the first term when $b=C$. The extra term is passive. For every possible query the voltage differences are at most $2e$, so return their midpoint slot by slot. This is a **single pair of systems** with a common transcript for the entire cheaper command space. Branching, repetitions and free resets cannot remove it. The reference world forces the policy to issue a schedule.

Choose $M$ large enough to violate $B$ at the first scheduling grid level strictly above $b$. The earlier contributions of $h^+$ are nonnegative. A sound schedule must therefore stay below or at $b$, where it must satisfy (1). When $b\le C$, a no-test schedule would have to exist. Both possibilities contradict the choice of price. [The opponent function](../fork/calibration.py) emits both slopes for any cheaper continuous command. The argument also works if only private randomness with pathwise guarantees is allowed.

## 3. Compute the minimum without enumerating schedules

For each fixed schedule the required delivered peak, if a new measurement is needed, is the maximum over slots with $x_j>C$ of
$$
\max\left\{x_j,\ C+\frac{2e(x_j-C)}{B-v_j(x)}\right\}. \tag{2}
$$

If $e=0$ omit the second term. With $e>0$ equality in the denominator at an exposed slot makes the price infinite. Expression (2) is rational for rational inputs. The schedule space is finite but can be enormous.

Let $S_j$ be the cumulative number of units executed by time $j$ and $A_j$ the cumulative arrivals. Put $S_{-1}=0$. No-advance and deadline constraints are $A_{j-d}\le S_j\le A_j$, with missing early arrivals zero and $S_J=A_J$. These inequalities are sufficient by executing the oldest waiting unit first. Summation by parts gives
$$
v_j=q\left[h^+_0 S_j-\sum_{i<j}(h^+_{j-i-1}-h^+_{j-i}) S_i\right].
$$

The coefficients subtracted from $S_j$ are nonnegative. Increasing an earlier cumulative prefix can only relax the present upper bound, including the bound on $x_j=q(S_j-S_{j-1})$. Greedily execute the largest legal number of units at each slot. Induction shows that this gives a simultaneous upper bound on the cumulative progress of **every** admissible schedule. The greedy schedule can always idle for a slot because earlier responses are decreasing. The idle tail then cannot make a passing profile fail.

This observation has three consequences.

- A single deadline shortfall rules out every allocation at a given exposure. Save the cumulative upper bounds through that deadline. For each slot the verifier tries one more unit. An arrival limit, current cap, or an electrical inequality must forbid it even when the previous upper prefixes are granted.
- To exclude **every strictly smaller exposure** than a candidate $b$, use $x_j<b$ and a strict inequality in (1) whenever $e>0$ and $x_j>C$. Unexposed slots retain their closed ceiling. Any profile satisfying these conditions admits a slightly cheaper exposure because it has finitely many slots. Conversely every cheaper profile meets these inequalities. For the infinite-price check, omit the upper exposure bound and require positive headroom whenever $x_j>C$ and $e>0$.
- For an ordinary known excess slope, greedy feasibility at $B$ gives the shortest delay, and a second integer search gives the smallest worst-case peak at that delay. Every attainable voltage lies on a common rational grid. A prefix obstruction one grid step below the proposed peak proves optimality. A completely unknown slope instead imposes a hard limit $x_j\le C$.

The inverse search alternates exact breakpoints (2) with interval halving. Its certificate consists of a feasible schedule and one strict prefix obstruction. The checker does not run the optimizer. One trial of a candidate exposure is quadratic in the number of slots, independent of the number of current units. The finite search has a resource limit. Hitting it is not proof of impossibility. [The prefix lemmas in Lean](../proofs/Calibration.lean) formalize a general integer row obstruction, the deadline consequence, rational chord inequalities and midpoint feasibility. The reduction of the physical class to those premises and the full inverse theorem are mathematical arguments here.

## 4. What if the new reading rejects the linear model?

For observed $y$ and delivered $s$, an upper excess slope for the profile through $s$ is $\max(0,y+e-h^+_0s)/(s-C)$ when combined with the upper core. A compatible lower core plus a nonnegative ramp supplies a witness whenever $y+e\ge h^-_0s$. A smaller observation contradicts the enlarged family.

When $y>h^+_0s+e$ every linear-only core is ruled out. The upper core and the chord itself are now physically admissible and attain the upper curve. Arbitrary steeper continuation beyond $s$ rules out relying on any larger current. If the original schedule fails this check, the software recomputes the earliest possible schedule using that exact upper response. A longer delay must be approved separately. The status does not silently change the brief.

In the [synthetic burst](../examples/accelerator) 9,900 pC must be delivered over a 100 ns slot clock. The nominal demand reaches 54 mA. There are two final idle slots and at most three slots of deferral. The calibrated band extends through 10 mA. With a 1 mA schedule grid, a 0.1 mA command grid, ±0.03 mA delivery variation and ±0.2 mV voltage error, the effective peak is 15 mA and the minimum command 15.1 mA. Less exposure leaves at most 9,200 pC by slot 9, where 9,700 pC are due. A new high reading from a hidden 0.65 ohm series element changes the necessary delay to four slots. [View the two outcomes](../results/accelerator/comparison.json).

## 5. More general kernels and prior work

If the response rings, one dominating decreasing kernel may be unavailable. The [general retiming search](../fork/retime_search.py) alternates candidate schedules and passive counterexamples. Its latency obstruction is a convex mixture of feasible port and time pairs. Let $c_j$ be the resulting linear voltage coefficient on scheduled current $x_j$ and $P$ a common peak cap. For nonnegative capacity prices $\lambda_j$, every schedule with delay at most $d$ has worst-case peak at least
$$
\sum_i a_i q \min_{i\le j\le\min(J,i+d)}(c_j+\lambda_j)-P\sum_j\lambda_j .
$$
Indeed the mixture is no larger than the worst case. Add the nonpositive term $\sum_j\lambda_j(x_j-P)$ and minimize each original unit independently over its legal destinations. A lower bound above $B$ rules out all such schedules. An upper proof uses the full-frequency verification of each revised reading. Gaps are reported explicitly.

Activity staggering and droop mitigation have a substantial literature, including [clock skew scheduling](https://ieeexplore.ieee.org/document/996772/) and [Orchestrator](https://ieeexplore.ieee.org/abstract/document/6733344). [Optimal recovery with observation errors](https://epubs.siam.org/doi/10.1137/20M1328476), convex interpolation, greedy service and adversarial indistinguishability are established ideas. Our research question combines a flexible design, a specified reference class requiring acceptance, an enlarged class requiring soundness and an exact lower bound against **any** policy of smaller amplitude. We have no independent priority determination. The result is conditional on the structure above and should be tested against sharper physical assumptions before deployment.


## 6. A ringing impulse on a discrete command grid

If the same upper kernel exists but the signs or ordering fail, the coefficient contacts and single-read chord argument still hold. Earlier voltages may now be negative. A continuation above exposure b with extra slope exceeding $(B + P\sum_{h_i<0}|h_i|)/(x_{next}-b)$ defeats any schedule exceeding b. Here $x_{next}$ is the first scheduling level above b and P bounds the scheduled current. A strong negative earlier contribution therefore cannot invalidate the indistinguishable-world argument.

For each fixed command on the instrument grid, use the worst delivered amplitude and the corresponding chord. Write every constraint as a linear inequality in the integer cumulative releases. The voltage law is the maximum of the pure linear drop and that drop plus the secant term, so require both inequalities at every slot. Clear denominators, divide by the greatest common divisor of the coefficients and round the right side down. The [independent integer checker](../fork/calendar.py) accepts a contraction only when the other variables, optimized in their current intervals, force the new bound. At a leaf it accepts a nonnegative combination of rows only if its minimum over that box strictly exceeds the combined upper limit. An integer split must cover both disjoint children. These are sufficient certificates even if the search never found a solution. A solver's bare infeasible status provides no evidence.

An upper schedule and a verified contradiction for the immediately preceding command code establish the precise grid price. Feasibility is monotone in the maximum command. On a smaller range the same pair can give the same responses even to an adaptive policy. This is the [retrospective extension](../results/ringing/README.md). All 64 stored lower proofs happened to close at one node. Separate regression tests require weighted contradictions and genuine branching. The continuous optimum for an unordered kernel is left open.

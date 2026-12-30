# How early can a voltage reading settle a pulse claim?

An engineer has a record of voltage immediately before a load step and at one early time. The question is whether a later voltage will be at least a specified floor. The price of another sample may be the delay required to observe it. Here we solve a one-sample question with continuous uncertainty in the number, strength and time scales of relaxation modes. A **price certificate** concerns two specified margins. An independent **endpoint certificate** addresses the original zero-margin claim, including when the data remain ambiguous.

## Physical scope and prior work

At time index k a dissipative relaxation model for the voltage drop after an ideal constant-current step is

\[
  D_k=\int_0^1 h_k(x)\,d\nu(x),\qquad
  h_k(x)=1+x+\dots+x^{k-1}.
\]

An atom of weight w at retention x strictly between zero and one contributes \(w(1-x^k)/(1-x)\) mV. For current I in amperes, use a parallel RC section with resistance \(w/(I(1-x))\) mΩ and time constant \(-\Delta/\log x\), where Δ is the sample interval. Add these sections in series. An atom at zero gives an instantaneous resistance. An atom at one gives a linear ramp, as from ideal capacitive discharge over the window. These are executable electrical responses. The theorem covers arbitrary finite positive measures, including mixtures with no known order.

The indexed reading has a signed residual bounded by \(e_k\). This is a **joint hypothesis** on reference subtraction, sampling, waveform, omitted mechanisms and sensor error. It allows arbitrary dependence within the box. For the tight lower bound, all simultaneous choices in the box must be admissible. A common calibrated bias can weaken the obstruction. Unknown initial polarization, temperature, strongly nonlinear kinetics and changes in the load can break the model.

The successive differences of D are a [Hausdorff moment sequence](https://arxiv.org/abs/1401.8052). Extremal representations for moment constraints are classical, including [principal representations](https://eldorado.tu-dortmund.de/items/5dea18cc-4fb5-4fa6-803c-13b4ba53ac0d). [Pulse fitting](https://www.sciencedirect.com/science/article/pii/S0378775316302270) and [voltage-constrained power prediction](https://www.mdpi.com/2624-8921/4/1/1) are established. The following specialization produces a measurement price and a pair of explicit defeating networks per cheaper test. No priority is asserted.

## The guarded one-sample theorem

The pilot gives \(L\le D_1\le H\) with \(0\le L\le H\). Let N be the deadline, b the drop budget, g a positive guard and \(e_N<g\) the endpoint error. A clear pass has **recorded** drop at most b − g. A clear failure has recorded drop at least b + g. Write

\[
 P=b-g+e_N,\quad F=b+g-e_N.
\]

These classes can be realized precisely when the underlying responses have \(D_N\le P\) and \(D_N\ge F\), respectively. If \(P<L\) or \(F>NH\), no observation is needed to separate the classes. This does not imply that the original claim is settled. Otherwise \(L\le P<F\le NH\) and \(H>0\).

For each offered intermediate step \(1<j<N\) let \(p_j\) be the largest possible drop at time j for a clear pass. Let \(q_j\) be the smallest possible drop at j for a clear failure. Then

\[
 p_j=
 \begin{cases}
 P & P\le H,\\
 H h_j(x_*) & P>H,\qquad h_N(x_*)=P/H,
 \end{cases}
 \qquad
 q_j=\max\left(L,\frac{j}{N}F,\ L+\frac{j-1}{N-1}(F-L)\right).
\]

**The least cost for one additional sample is the lowest price among permitted j satisfying \(q_j-p_j>2e_j\).** If none satisfies it, every single sample can be defeated. A purchased sample guarantees only that both margin classes cannot remain possible. The gap between them may still contain unresolved units. This statement does not lower-bound experiments taking several samples.

**Proof.** As a function of \(h_N\), the earlier kernel \(h_j\) is increasing and concave. Its derivative is \(h'_j/h'_N\). In the ratio, the numerator contains the first j − 1 positive terms of the denominator. Every omitted term has higher degree than every retained term, so the ratio decreases on the open interval. Extend by continuity. A supporting tangent has nonnegative slope and nonnegative intercept, since the curve begins at (1,1) with slope 1. Integrating a tangent at \(x_*\) gives the stated upper bound for the pass class. One mass H at the root attains it. If P is at most H, simply put mass P at zero, since \(h_j\le h_N\).

For failure use the chord between (1,1) and (N,j), \(h_j\ge(j/N)h_N\), and \(h_j\ge1\). They give the three stated bounds. Set total mass \(M=\max(L,F/N)\). Put \((F-M)/(N-1)\) at one and the remainder at zero. This attains the largest bound. In particular, the same two extremal responses furnish all step bounds at once.

The two projected sets are intervals by convexity. A pass is possible at L, which is no larger than \(q_j\). If the extrema are reversed, mix the extremal passing network toward mass L at zero to produce a pass reading exactly at \(q_j\). Otherwise their gap can be hidden precisely when it is at most \(2e_j\), by reporting their midpoint. Equality permits a common report. A lower bound for a randomized choice required to succeed on **every** random branch follows by fixing the branch. No average-case statement follows. □

## Sharp bounds after buying a reading

Let \(B\le D_j\le C\) be the new evidence. Feasibility is equivalent to \(C\ge L\) and \(B\le jH\) for nonempty input intervals. The maximum intrinsic drop at N equals

\[
 U=\min\{NH,\ NC/j,\ L+(N-1)(C-L)/(j-1)\}.
\]

The first two bounds follow from \(h_N\le N\) and \(h_N\le (N/j)h_j\). The last is the same chord rearranged. For \(C\ge jH\) put H at one. For \(jL\le C<jH\) put C/j at one. Otherwise mix mass L over zero and one to reach C. All three witnesses satisfy the complete evidence.

The minimum is \(\max(L,B)\) when \(B\le H\), obtained at zero. For \(B>H\) the minimum is \(Hh_N(u)\) where \(h_j(u)=B/H\). The inverse of the concave curve above has an increasing derivative starting at one. Its supporting line has a nonpositive intercept. Applying the lower bound B and mass upper bound H to this line proves the claim. Mass H at u attains it. Add the endpoint error interval and reverse signs to recover the voltage interval.

## Verification

[The generator](../fork/pulse.py) brackets roots by rational bisection and rounds supporting lines outward. [The plan checker](../fork/step.py) does not call the root solver. It checks each proposed inequality over the full interval with the generic rational polynomial kernel. It also evaluates both networks and compares their projected drops. Only a proved strict separation buys a positive recommendation. An arithmetic gap near tangency can leave the cost unresolved. An overlap certificate includes a common report, even when its two network witnesses are mixtures. The actual endpoint judgment is an ordinary `fork.certificate/1` bundle. Recheck it against the original question and reading with `fork pulse-check`.

[The fixed study plan](pulse-plan.json) specifies a retrospective test of these assumptions on [published HPPC measurements](../data/pulse/README.md). The zero-margin judgment is scored even when no sample is purchased. Every requested read is charged. A pulse ending before the target is censored. Its absence is not a recorded violation or permission to keep operating.

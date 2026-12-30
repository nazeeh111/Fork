# Passivity does not license interpolation

This is an assumption-removal test for a source impedance, not a prescription to build a high-Q part. The plant may be any stationary passive one-port with finite response at the frequencies used. Component limits, degree and peak caps are deliberately removed. The load, measured data, sign convention and error bounds stay fixed.

## Exact passive twins

Let \(f_i>0\) be distinct rational frequencies and \(z_i=r_i+jx_i\) be rational complex data with \(r_i>0\). There is a series circuit of at most \(2m\) parallel RLC tanks with positive element values that interpolates all \(m\) points **exactly**. The elements are rational in normalized angular-frequency coordinates. SI conversion uses \(2\pi\).

Here is the construction implemented in `fork/openport.py`. For each i pick an integer \(d_i>|x_i|/r_i\) and set \(g_i=1/(1+d_i^2)\). For each sign \(s\in\{-1,+1\}\) define a unit response

\[
u_{i,s}(f)=\frac{1}{g_i+j[(K-sg_i d_i)f/f_i-K f_i/f]}.
\]

For \(K\ge1\), both reactive coefficients are strictly positive. At \(f_i\), this response is \(1+jsd_i\). At every other fixed sample it tends to zero as \(K\) increases. Write the samples in real-imaginary order and use these \(2m\) columns to form a real matrix \(A_K\). Its limit consists of invertible two-by-two diagonal blocks with columns \((1,\pm d_i)\). The limiting solution has strictly positive weights \((r_i\pm x_i/d_i)/2\). Matrix inversion is continuous on the invertible matrices. Thus all sufficiently large finite K give positive weights. Positive rational K give a rational system and rational weights. The existence statement does not rely on a numerical tolerance.

For normalized weight \(w\) in ohms, take \(R=w/g\), \(C=(K-sgd)/(2\pi f_i w)\), \(L=w/(2\pi f_i K)\). All components are positive and every branch is damped. We search a finite geometric sequence of K and use fraction-free elimination. Exceeding the work limit is inconclusive. The verifier only needs to add the rational tank impedances at the stated frequencies and compare them with the desired vector. The machine artifact uses hexadecimal numerator and denominator strings to retain exact, sometimes large, integers. An ngspice netlist is a second, floating-point replay.

**Interpretation.** Exact positive-real data at finitely many tones permit *independent* strictly positive real and arbitrary imaginary values at every other positive tone. A point at zero real part may require a separate boundary argument. We refuse that case. Frequency interpolation of a passive transfer function is related to classical [boundary interpolation](https://people.kth.se/~johan79/papers/KL2009Boundary.pdf) and [network synthesis](https://api.repository.cam.ac.uk/server/api/core/bitstreams/4a496c9a-9083-419e-8c0a-94cebf184864/content). We make no priority claim for the general interpolation phenomenon. Our use of this elementary positive-tank construction is to produce concrete paired circuits, check the actual coordinates by rational arithmetic, and turn the construction into an experiment-cost test.

## A closed-form worst-case diameter and an adaptive equality

Consider a dissipation claim \(p=b_0+\sum_i w_i r_i\) with \(w_i\ge0\). Intersect all existing reports into independent component intervals. Clamp real coordinates below at zero. Assume the box meets the strictly positive orthant and there are admissible values strictly below and above the threshold b. A future test a reports any subset of coordinates with known component radii \(e_{ai}\). Prices are additive and independent of the values. Assume errors can vary independently in their boxes.

For a set S define

\[
d_i(S)=\min\{U_i-L_i,\min_{a\in S,\ i\in a} 2e_{ai}\},
\qquad W(S)=\sum_{i:w_i>0} w_i d_i(S).
\]

An empty minimum is infinity. The supremal width of any remaining interval that straddles b equals \(W(S)\). The least *worst-case* cost among deterministic, adaptive strategies that guarantee crossing width at most \(\tau\) is exactly the minimum fixed-set cost with \(W(S)\le\tau\).

**Proof.** Any surviving pair differs by at most \(d_i(S)\) per coordinate, giving the upper bound. For the converse choose a strictly positive anchor vector v in the initial box at the threshold, interpolating the passing and failing points. For an interval [L,U] and desired length \(d=\min(U-L,2e)\), let

\[
s(d)=\min\big(\max(L,v-d/2),\,U-d\big).
\]

Omit the last clamp for an infinite upper endpoint. Answer the test with \(s(d)+d/2\). The posterior interval is exactly \([s(d),s(d)+d]\), even when the box truncates the report. These intervals contain v and are nested because \(s\) is nonincreasing and \(s+d\) is nondecreasing. Imaginary and unused coordinates can report v. This rule is fixed in advance for all tests. Every queried subset preserves the full worst-case widths simultaneously. The resulting box contains v and the objective range straddles the threshold in the closed sense. Its extrema are feasible or approachable by strictly positive rational points, realized by the construction above. Thus stopping on that branch with \(W(S)>\tau\) is impossible. The anchor itself makes this branch physically attainable. Conversely a fixed minimizer attains the bound. □

The open-port code searches the discrete product of coordinate precisions with additive positive costs. It drops tests that do not improve any coordinate. Repeating the same bounded test cannot shrink this worst-case branch. In particular, **if any loaded real coordinate is unbounded and no permitted test measures it, no adaptive strategy suffices**. Nearby frequencies can be arbitrarily close without changing that conclusion. No restriction on design topology follows from this negative result. A tighter model requires extra physical evidence.

## Limits that matter

- The formula applies to positive weighted linear losses and independent coordinate reports. A known degree bound, finite material envelope, shared calibration bias or causally coupled state can destroy the product property. The bounded model uses a different certificate.
- The upper endpoint need not be attained in an open positive orthant. The program distinguishes suprema, displayed examples and equality at a decision boundary. The cost claim is issued only for a strict prior crossing.
- The price is for a declared **width** including the hard branch. A narrow interval crossing the threshold still gives an unresolved binary result. No statistical independence is being inferred from repeated measurements.
- The physical point of the test is to expose exactly which manufacturing or topology restriction supports a release. Extremely high Q or improbable values warrant a documented exclusion. They are not evidence that a real unit contains the synthesized network.

# One resistor, every terminal sample, unbounded internal stress

A mathematical stress test for linear, passive, time-invariant one-ports. No assertion that the unknown unit has this construction. It permits ideal lossless elements, arbitrarily large values, exact tuning and behavior outside the measured band that a real board may exclude.

## Proposition

Fix \(m\) distinct positive real frequencies. At each give a finite complex impedance \(z_i=r_i+jx_i\) with \(r_i\ge 0\). There is a transformer-free series-parallel circuit with one positive resistor, \(2m\) positive inductors and \(2m\) positive capacitors matching all samples exactly. Its topology, the resistor, and the parallel resonance frequencies inside the two LC ladders can stay fixed while the voltage of its first series inductor grows without bound at **every** listed tone with nonzero applied current. No additional element is needed. Consequently, even agreement on *all* terminal experiments in a finite menu is compatible with unbounded internal voltage in this class. Here impedance measurements have no frequency uncertainty. Do not extrapolate to finite-band measurements, damping bounds or known component tolerances.

### Interpolate a real reactance sequence

Sort \(f_i\) increasingly. Set \(s_i=f_i^2\), \(p_1=0\), \(p_i=f_{i-1}f_i\) for \(i>1\). The poles strictly interlace the samples. Put

\[
A(u)=\prod_i\frac{u-s_i}{u-p_i},\qquad
H(u)=A(u)\left(d+\sum_i\frac{v_i}{f_i A'(s_i)(u-s_i)}\right).
\]

The apparent poles at \(s_i\) cancel and \(f_iH(s_i)=v_i\). At each \(p_i\) the residue of A is strictly negative by interlacing. Choose d positive and large enough to make the bracket positive at every \(p_i\). Thus

\[
H(u)=d+\sum_i \frac{b_i}{p_i-u},\qquad b_i>0 .
\]

For \(u=f^2\), the reactance \(fH(f^2)\) is a series connection of an inductor, a capacitor for \(p_1=0\), and \(m-1\) parallel LC tanks. In mΩ and Hz the first inductance is \(d/(2000\pi)\) H. A section with \(p>0\) has \(L=b/(2000\pi p)\) H and \(C=1000/(2\pi b)\) F. The same C at zero p is the series capacitor. Increasing d by \(\Delta\) adds \(\Delta A(u)\) to H. It preserves the samples and strictly increases every section coefficient.

### Match the real and imaginary parts simultaneously

Choose \(R>\max_i r_i\). Put \(h_i=\sqrt{r_i(R-r_i)}\), \(X_i=R h_i/(R-r_i)\) and \(Y_i=x_i-h_i\). Build the two reactances X and Y as above. Take

\[
Z(f)=jY(f)+(R\parallel jX(f)).
\]

At sample i the parallel combination is \(r_i+jh_i\), including the case \(r_i=0\). This proves the result. With the first series inductor in Y and current \(I_i\) in amperes, its voltage in mV is \(I_i f_i d\). Every positive increment of d in Y preserves all measured impedances. The voltage can exceed any prescribed finite threshold. Two finite circuits with strict slack also persist under sufficiently small parameter perturbations when the sensor tolerance is positive, by continuity at the finite sampled frequencies. This qualitative argument gives no manufacturing tolerance or finite-Q guarantee.

**The closed boundary matters.** The earlier strictly damped construction covers \(r_i>0\). The present one covers \(r_i=0\) when ideal lossless elements are allowed. Therefore the projection on finitely many positive-frequency port responses is exactly a product of closed right half-planes in this bigger class. The cost formula for independent reports in [the interpolation note](interpolation.md) then extends to closed boxes with positive-width task crossing. The original damped checker retains its cautious zero-boundary behavior.

## Certificate and numerical cross-check

The ideal construction uses rational operations and a positive square root per tone. `fork/foster.py` bounds each root by rational endpoints using integer square roots, propagates them through the linear coefficient formulas with outward rounding, then independently evaluates the midpoint circuit by exact fractions. The finite circuit is an approximation. The mathematical identity refers to the formula above with exact roots. ngspice uses rounded SI component values and is a third, floating-point object. The verifier reports the maximum absolute component discrepancy separately for each replay.

The [rail pair](../results/rail/hidden/pair.json) agrees at all eight menu frequencies. At 80 kHz with 2 A RMS the two voltages across L1 lie in [12.07609786, 12.07609787] and [513.07609786, 513.07609787] mV. This is a single-tone stress test. [A second construction](../results/foster/g05-r06/embedding.json) interpolates all 51 published BIT-EIS samples in a held-out record that contradicted the restricted model on the pilot alone. Constructing a network after looking at the full spectrum cannot establish predictive power.

**Prior art.** [Foster synthesis](https://doi.org/10.1002/j.1538-7305.1924.tb01358.x) and [Darlington synthesis](https://www.nasonline.org/wp-content/uploads/2024/06/darlington-sidney.pdf) are classical. Darlington's approach already realizes suitable positive-real impedances by lossless networks terminated by one resistance. Boundary interpolation and related circuit synthesis precede this work. The candidate contribution to check for overlap is the elementary finite-menu recipe, with fixed interlacing poles, topology and dissipation, paired internal-stress obstructions and its use in experiment and design certificates. No priority or minimal element count is asserted.

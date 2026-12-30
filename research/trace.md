# Verifying a new waveform without selecting a circuit topology

[Run a job](../docs/trace.md) · [Independent checker](../fork/trace_check.py) · [Frequency enclosure](../fork/spectral.py) · [Price of extending the calibrated range](calibration.md)

A bench has a current injector, a voltage meter and a small set of old transients. A designer asks whether a **new** current waveform will make the supply drop more than a specified amount. A fitted simulator can produce a plausible trace. It is much harder to decide whether the observations actually exclude a different response, especially if one extra resonance can change the answer. We derive a verification and experiment design procedure for that question.

## 1. What was measured?

Fix a time slot of duration $T$. Use signed incremental current at a single collocated port. On slot $j$ the source holds $x_j$ mA. Write $v_j$ for the mean incremental drop in mV over precisely that slot. A positive drop consumes power for positive current. Each acquisition begins at the **same zero state**. We assume a causal stationary linear port whose input work on every such finite drive is nonnegative. Voltage must be integrable on the slots. In particular, ideal differentiated jumps with an undefined distribution of impulse work are outside the measurement contract.

There are no assumptions on the number or arrangement of hidden electrical states. The class can include distributed dynamics, delay, arbitrarily many resonances and lossless storage. It does assume stationarity, linearity and passivity at the selected port. An actively regulated rail may violate all three. An independently justified small-signal operating range is required. A current measured as an average on a varying load cannot silently be reinterpreted as a held step.

A zero-state convolution gives
$$
v_j=\sum_{i=0}^j h_{j-i}x_i .
$$
The three supported functionals are a specific $v_j$, the largest $v_j$ on the submitted horizon, and the net input work $T\sum x_j v_j/1000$ in pJ for $T$ measured in ns. A positive drop is the protected direction. Overshoot of the opposite sign, instantaneous maxima inside a slot, energy already present in the circuit and conditions after the last included slot have no guarantee. Include a tail of zero command slots to price recovery.

## 2. The complete finite response cone

**Representation.** There is a nonnegative finite measure $m$ on $[-1,1]$ such that
$$
h_0=\int dm,\qquad h_k=2\int T_k(c)\,dm(c)\quad (k>0),
$$
where $T_k(\cos\theta)=\cos(k\theta)$.

Indeed the symmetric part of the causal convolution has first row $(h_0,h_1/2,h_2/2,\ldots)$. Nonnegative work for every finite current makes every Toeplitz section positive semidefinite. The classical trigonometric moment representation gives a positive measure on the unit circle. Symmetrizing and pushing it through the cosine map gives the formula. Conversely the work divided by the time conversion factor is the integral of $|\sum_j x_j e^{ij\theta}|^2$. Thus the representation loses no condition at the discrete observation level. A section involving $n$ lags has a realization by at most $n$ atoms by finite-dimensional convexity, normalizing by $h_0$ when nonzero. The zero measure covers zero mass. See [Vandenberghe, semidefinite programming and experiment design](https://archive.birs.ca/files/2017/17w5007/files/vandenberghe.pdf) and the [partial trigonometric moment problem](https://perso.uclouvain.be/paul.vandooren/publications/DelsarteGKV83.pdf).

**Physical sufficiency.** These are more than numerical sequences. Put a capacitor and inductor in parallel. The impulse response of its impedance is $\cos(\omega t)/C$ for $t\ge0$. Take $\theta=\arccos c$, $\omega=\theta/T$, and for mass $a>0$ choose
$$
C=\frac{T}{2a}\left(\frac{\sin(\theta/2)}{\theta/2}\right)^2,
\qquad L=\frac1{C\omega^2}
$$
in SI units. The product of two integrated rectangular slots gives the squared sine quotient. At lag zero the triangular integration region has half the square integral by symmetry. Thus the voltage coefficients are exactly $a$ and $2a\cos(k\theta)$. At $\theta=0$ use a capacitor alone. Series connection adds the coefficients. A network realizing any finite admissible section therefore exists with ordinary ideal passive elements. A lab can exclude ideal or very high quality resonators with additional evidence. No manufacturing feasibility follows from the construction.

A second witness encoding specifies a finite kernel $h$ with $h_0+\sum_{k>0}h_k T_k(c)\ge0$. Use this as density against uniform angle on $[0,\pi]$. Orthogonality gives exactly the supplied response and zero later lags. This is a sufficient encoding. A truncated sequence with a negative density polynomial may still have another positive completion. For SPICE export, averaging at $\theta_i=(i+1/2)\pi/n$, $0\le i<n$, integrates every cosine through degree $2n-1$ exactly, as follows by summing a geometric series. Products of the density and the required moment polynomials have degree at most $2n-2$. Component rounding and simulated finite edges enter the numerical comparison only.

## 3. Exact proof of a numerical bound

For a given current, the response at $j$ has Chebyshev coefficients
$$
r_j=(x_j,2x_{j-1},\dots,2x_0).
$$
Every observed interval gives two inequalities $\int a_i\,dm\le b_i$. A bound $H$ on the total mass may be supplied explicitly. It can also follow from a measured slot. Since $|h_k|\le 2h_0$ for $k>0$, a reported pair $(x,v)$ with current radius $\eta$ per command and voltage radius $e$ implies

$$
h_0\left(|x_j|-2\sum_{i<j}|x_i|-(2j+1)\eta\right)\le |v_j|+e .
$$

Only positive coefficients of $h_0$ give usable caps. Take the smallest. This makes a separate assumption about a maximum impedance unnecessary after a suitable reset step. Each reported slot then has an effective error $e+(2j+1)H\eta$. The expansion is conservative because delivery errors affect several slots together. A witness must also fit the original voltage boxes at the nominal delivered current. It never acquires feasibility just by using the inflated errors.

For any nonnegative multipliers $\lambda_i$, an upper bound on the integral of a target polynomial $r$ is

$$
\sum_i\lambda_i b_i + H\max\left(0,\sup_{-1\le c\le1}\left[r(c)-\sum_i\lambda_i a_i(c)\right]\right).
$$

A negative bound at $r=0$ proves inconsistency. A compatible physical witness is required for any ordinary conclusion. Bound the maximum of many target readings by checking each one. For a lower bound on the maximum use a convex combination of the readings and upper-bound its negative. This last step matters. Every explanation could fail at some time even though no particular time is necessarily bad. The result brackets both extrema and exhibits feasible responses with an explicit distance to each outer endpoint. It certifies an ambiguity only with actual witnesses on the two sides.

The search uses sampled frequencies, LP dual variables, and refinement near active modes. **No frequency grid is accepted as a bound on a continuum.** With $c=2t-1$, expand $T_k(c)$ as the real part of $(\sqrt t+i\sqrt{1-t})^{2k}$. Multiply by $(t+(1-t))^{n-k}$ to express all terms at a common degree. The normalized Bernstein basis is nonnegative and sums to one. Its largest control coefficient is therefore an upper bound. Midpoint subdivision gives exact integer numerators over one common denominator on each dyadic cell. The checker splits the largest remaining upper bound, retains the best attained endpoint, and rounds outward. At its work limit the enclosure remains valid. It also intersects with the elementary sum of absolute nonconstant coefficients plus the constant. See [the integer implementation](../fork/spectral.py). The final comparisons use rational arithmetic. Unsupported complexity or lost numerical feasibility can cause abstention.

## 4. How much must a new experiment reveal?

Let $\mathcal P$ be the compatible kernels with all protected outputs at most $B-G$. For a particular failure time $t$, let $\mathcal F_t$ have its reading at least $B+G$. Project both sets onto their first $k$ coefficients. With exact delivered currents these are compact convex sets under the stated mass cap. Write $\Delta_t$ for the difference of the failure and passing projections. When either class is empty, no separation is needed for that time.

**Proposition.** For one linear property, symmetric command box $[-A,A]^k$, exact delivery, reset and independent bounded voltage errors $e$, the smallest sufficient experiment length is the first $k$ with
$$
A\min_{d\in\Delta_t}\|d\|_1>2e .
$$
Here length is charged per held slot and reset charges are nonnegative. If the maximum length fails, arbitrarily many adaptive acquisitions cannot distinguish the two clear classes in the worst case.

For necessity, a minimizing pair with $A\|d\|_1\le2e$ can report a common midpoint voltage for **each slot of every drive** of length up to $k$. Prefixes see only a subset of the same differences. An adaptive policy can be followed on this common transcript, including repeated resets. For sufficiency, convex compact minimax interchanges the minimum over $d$ with the maximum over the command box of $u\cdot d$. The inner support function is $A\|d\|_1$. A maximizing $u$, played in reverse order, separates every opposing pair by its final voltage alone. The result identifies the measurement without identifying a port. Equality allows a common report.

The numerical routine searches for a shortest separator by optimizing a linear combination of the two sets of dual inequalities with the drive samples as variables. It validates the command **after** quantization, polarity and jump constraints. For one-sided commands the absolute support used for the lower proof is $A$ times the larger of the positive and negative coefficient sums. This can give a bracket. Multiple peak times form a union of failure sets. They may need different scores or drives. Fork tries to cover several with one capture. A signed combination of the measured voltages with weights $w_j$ has error at most $\sum |w_j|[e+(2j+1)H\eta]$. The upper proof separates every remaining failure set from the joint passing set. The lower proof checks a common opposing pair on every cheaper length. The claimed minimum is emitted only when both prices agree. A policy may use different arms, schedules or hidden states outside these restrictions.

An unguarded verdict still requires the entire interval at the actual threshold. Reporting a value between the two clear margins may exclude both, and eliminating the worst witnessed pair may leave many other failures. [The update operation](../fork/trace_flow.py) charges every requested acquisition, checks actual delivery and reconstructs the question.

## 5. Position relative to earlier work

Worst-case droop for a specified distribution network and bounded current is an established task. See [Fast Prediction of Worst-Case Voltage Droops](https://iris.polito.it/handle/11583/2989144). Here the load is proposed and the transfer response itself is unknown. [Guaranteed diagnosis by zonotopes](https://doi.org/10.1016/j.automatica.2014.03.016) separates predefined models with bounded disturbances. [Convex hypothesis testing](https://arxiv.org/abs/1311.6765) and [computational optimal recovery](https://epubs.siam.org/doi/10.1137/20M1328476) supply broad frameworks. The Toeplitz and minimax ingredients are classical. Our candidate contribution is the end-to-end conversion from incomplete voltage histories to physically executable adversaries, a continuous-frequency proof and a constrained experiment invoice. The next question is how much evidence is needed if the design itself can change. [Calibration and repair](calibration.md) makes those quantifiers explicit.


## Two ways to avoid treating a sensor assumption as physics

A density polynomial is a convenient sufficient witness. If it becomes negative, the [finite Toeplitz check](../fork/toeplitz.py) works directly on the measured lags. Put $c_0=h_0$ and $c_i=h_i/2$ for $i>0$. Form the matrix $T_{ij}=c_{|i-j|}$. Positivity is necessary by the work identity. It is sufficient at a finite horizon by the classical [Toeplitz Vandermonde decomposition](https://arxiv.org/abs/1605.02431).

One proof takes Gram vectors $v_i$ of T. The map $v_i\mapsto v_{i+1}$ on all but the last vector preserves every scalar product, hence defines an isometry even if some vectors are dependent. Extend it orthogonally on the complements to U. For $S=(U+U^T)/2$ the moments are $\langle v_0,T_j(S)v_0\rangle$ by the Chebyshev recurrence. The eigenvalues of S and squared projections of $v_0$ supply the required positive measure. This also yields a numerical circuit export by factorization and singular-value decomposition. The export checks all reconstructed moments before running.

The rational checker uses the standard forward prediction recurrence. Given the coefficients predicting the next value from its predecessors, form the difference between the new moment and its prediction. This is the covariance of the forward and reversed prediction residuals, whose common squared norm is the old pivot. The resulting two by two Gram block is positive exactly when the difference in absolute value is at most that pivot. For a positive pivot divide the difference by it to obtain the reflection coefficient k, update the predictor with its reversed copy, and multiply the pivot by $1-k^2$. These are scalar orthogonal projection steps. If the pivot vanishes, every later difference must vanish by the zero-norm relation and its shifts. Choose zero reflection at an unspecified step. The [tests](../tests/test_toeplitz.py) also enumerate every principal minor in a small grid. Neither an eigenvalue tolerance nor a simulated voltage decides membership.

An impulse with unknown amplitude a in a positive interval and exact zero afterward has constraints $y_i-e\le a h_i\le y_i+e$. Row-wise division alone permits a different a in each slot. Those relaxed intervals are legitimate for outer bounds. An actual witness must pass the intersection of all restrictions on the **same** a, including reversed inequalities for negative coefficients. This is what `impulse_drives` checks. If the 0.98 to 1 mA interval requires 0.98 for the first coefficient and 1 for the second, that candidate is rejected.

[Input contract](../docs/waveforms.md) · [Bounded readback and complementary purchases](menu.md)

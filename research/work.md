# How much can a peak-limited test certify about a larger drive?

[Operating contract](../docs/work.md) · [Rational checker](../fork/work_check.py) · [Price study](../results/work/summary.json) · [A second pricing theorem](seven.md)

A fixture that can only deliver a quarter of the design's peak current need not measure a quarter-scale copy. It can seek other currents that preserve the electrical functional of interest. This is useful only when we can say which physical assumptions make the substitution valid. We derive four checks for that decision.

1. A finite identity proves an error bound simultaneously for all unknown stationary linear port dynamics, including distributed and delayed responses.
2. Passive resistor and transmission-line pairs give lower bounds against adaptive designs with individual analogue amplitudes.
3. A repeatable change in series resistance gives a computable price for assuming stationarity.
4. A passive nonlinear element makes every in-range measurement identical while changing the target. This turns a large statistical-looking improvement into a conditional engineering claim with an explicit boundary.

The evidence consists of mathematics, machine-checked certificates and constructed simulations. The example was deliberately selected for a large peak ratio. See [the design note](work-plan.json). There is no hardware result.

## 1. What the meter returns

Let $p$ be a triangular current pulse of height $I$ mA and duration $T$ ns. It starts and ends at zero, with linear edges and a peak halfway through. For a finite vector $x$, the drive is a sum of copies $x_j p(t-jT)$. All drives start in the same zero state. We observe just one number, the incremental input work $W(x)=\int i(t)v(t)\,dt$ over the drive. Units are pJ. Work may go into stored energy. The quantity does not isolate heat or peak stress.

A zero-state real linear time-invariant port with finite pairings has

$$
W(x)=\sum_{k=0}^{n-1} h_k C_k(x), \qquad
C_k(x)=\sum_{j=k}^{n-1}x_j x_{j-k}.
$$

Indeed expand the bilinear pairing between input pulses and their output responses. Translation invariance makes each coefficient depend only on the lag. For a causal port the inputs have disjoint interiors and a later pulse cannot affect earlier work. Alternatively combine the two directions at each nonzero lag. Either derivation defines $h_k$ with no factor of two in $C_k$. Zero padding is used throughout. There is no periodic wrap. The lag identity needs no bound on circuit order, smoothness or impulse-response length.

Allow an additional series resistance $d_j$ that is constant during slot $j$ and repeats with the same index after each reset. Assume $|d_j|\le D$ and the total port remains passive. The extra work is $\kappa \sum_j d_j x_j^2$, where $\kappa=I^2 T/3000$ pJ per ohm follows from the mean square of a unit triangle. The perturbation can reduce an existing positive resistance. The lower constructions always retain a nonnegative net resistance. Unrelated drift between experiments, nonzero initial states and source-dependent changes are outside this model.

## 2. An estimator with a checkable worst-case error

Write $x$ for the design and $y_i$ for prior or proposed probes. A measured report $b_i$ differs from $W(y_i)$ by at most $e_i$. All signs may conspire. If rational weights $w$ satisfy $C(x)=\sum_i w_i C(y_i)$, then

$$
\left|W(x)-\sum_i w_i b_i\right|
\le \sum_i |w_i|e_i
+\kappa D\sum_j \left|x_j^2-\sum_i w_i y_{ij}^2\right|.
\tag{1}
$$

Substitution cancels every stationary lag exactly. The remaining independent error and resistance boxes give the right side by the triangle inequality. A checker needs only additions, multiplications, comparisons and a compatible witness. If an estimator crosses the threshold, abstain unless two explicit opponents establish ambiguity. The numerical search may fail to supply a compatible port. Fork then returns unresolved.

For a finite menu, [the exact linear program](../fork/work_linear.py) maximizes the change in the design functional over signed deviations of all lags and all bounded resistance changes. It imposes $|\Delta W(y_i)|\le e_i$. The dual minimizes (1). Keeping independent lag columns and merging duplicate resistance columns preserves this problem. Both objectives are checked, then a separate procedure attempts to realize the adversarial motion inside the passive cone. The algebraic relaxation includes nonphysical motions. Only a realized pair can certify a matching lower bound.

The planning objective is to exclude the coexistence of $W(x)\le B-G$ and $W(x)\ge B+G$. A radius **strictly** below $G$ suffices. At equality the two boxes can touch. Even a successful plan may leave the unguarded threshold $B$ undecided. After a reading, `work-read` checks a feasible circuit and applies the interval to the unguarded threshold. The result field `ambiguous` for this conservative interval means the bound crosses. Apply the endpoint witness check before inferring that both outcomes are attainable.

### Physical realization of a motion

An ideal lossless transmission line of characteristic impedance $Z>0$, round trip $kT$, and resistive load $Z(1+r)/(1-r)$ for $|r|<1$ has input impedance $Z(1+r z^k)/(1-r z^k)$ in the slot-delay variable. Expanding the geometric series gives $h_0=\kappa Z$, $h_{mk}=2\kappa Zr^m$. Series ports add. To synthesize a requested nonzero lag coefficient $u$, process lags in increasing order and let $u$ denote the residual after earlier echoes. Choose $Z=2|u|/\kappa$ and $r=\operatorname{sign}(u)/4$. This sets that lag and leaves earlier ones fixed. The sum of new later absolute coefficients is at most $|u|/3$. Thus a requested sidelobe vector of absolute sum $L$ consumes at most $3L$ of diagonal work coefficient. Use a nonnegative series resistor for the remainder. The solver checks every residual and resistance. Failure of this construction leaves feasibility open.

For a proposed pair on opposite sides, offer every probe the response of a common resistor with work coefficient $B/\|x\|_2^2$. A test destroys the pair if either port is incompatible with this report. [Fork's cover algorithm](../fork/cover.py) finds a cheapest set hitting all known pairs. Search solves for another motion surviving that set, adds the corresponding cut and repeats. [The transcript lemma](../proofs/Information.lean) explains why this lower price holds even for branching policies. A matching upper certificate proves the exact price. An unmatched pair of prices remains a bracket. Bounds at most 16 menu entries, 128 generated cuts and the implementation work caps keep local search finite.

## 3. A universal noise and variation floor

Suppose a trial has at most $N$ slots, $|y_i|\le1$, absolute error $\alpha+\beta n$ at length $n$, and fixed reset charge $r$ in addition to active slots. Charges do not change sensor error. Let $E=\sum x_i^2$, $q_i=x_i^2$, and $H=\{i:q_i>E/N\}$ over the zero-padded design. Write $K=|H|$. Define

$$
\delta=\min(\kappa D,\alpha/(2K)),\quad
c=(\alpha-2K\delta)/N,\quad
R=E(\beta+c)+2\delta\sum_{i\in H} q_i .
\tag{2}
$$

Use $\delta=0$ if $K=0$. The certificate tests nonnegative component values and pilot compatibility. These are necessary premises for this lower bound.

**Theorem.** If the following two ports are admissible, no estimator, regardless of the number or adaptive selection of trials, has uniform error below $R$. Start from work per squared unit $B/E$. In either direction add the signed constant $\beta+c+\delta$, plus synchronized slot changes of the same sign times $\delta$ on $H$ and its negative off $H$. Divide coefficients by $\kappa$ to get ohms. The perturbation of any probe is bounded by

$$
(\beta+c)\sum y_i^2 + 2\delta\sum_{i\in H} y_i^2
\le \beta n+cN+2\delta K=\beta n+\alpha.
$$

The center report therefore survives in both worlds forever. Yet the targets differ by $2R$. At least one estimation error is at least $R$. If $R\ge G$, suitably scaled ports at the two margins also defeat any decision policy when compatible with the history.

For a full-peak design pair whose autocorrelations sum to $2N C(x)/E$, the equal-weight estimator $E/(2N)$ has resistance residual $\sum_i |q_i-E/N|$. Since the deviations sum to zero, this is $2\sum_{i\in H}(q_i-E/N)$. For $2K\kappa D\le\alpha$, (1) and (2) coincide. The resulting guarantee is minimax conditional on the admitted ports. Large $D$ may leave a gap. The program reports both sides.

A separate cap $\sum_i y_i^2\le A$ gives a simple independent lower bound

$$
R_A=E\min_{1\le n\le N} \frac{\alpha+\beta n}{\min(A,n)}.
$$

Use two constant resistors differing from the center by $R_A/(\kappa E)$ when both fit. This is also a test against misleading efficiency comparisons.

## 4. Why the last sample can force two complete trials

Suppose the target ends before slot $N$. Replace $N$ by $N-1$ in the **denominator of c only**, keeping $H,K,\delta$ fixed. Add a final-lag coefficient of magnitude $c$ with a selectable polarity, reversed between the worlds. The added lag leaves the target unchanged. If the resulting unscaled motion reaches radius at least $G$, scale down to $G$ and check history and positivity for both polarities.

Any path with price below $2(N+r)$ has at most one trial of length $N$. Short trials never see the extra echo. For the unique full drive, choose the polarity so its effective squared sum is $S-|y_0 y_{N-1}|$, where $S=\sum y_i^2$. For $a,b\in[0,1]$, $0\le a^2+b^2-ab\le1$. This follows by ordering $a,b$ and bounding the smaller square by their product. The effective sum is therefore between zero and $N-1$. The remaining $\beta S$ and illuminated-slot terms obey the previous bound. The two directions admit the center report on the entire path. The same fixed reporting rule applies before any action is chosen. It is sufficient to choose an opposing pair after seeing the cheap list. [Lean checks this argument](../proofs/Work.lean) under the named response premises.

For the [49-slot proposal](../examples/work/spec.json), $N=196$, $E=49$, $\alpha=1$, $\beta=0.001$, $\kappa=0.1$ and $G=0.30$ pJ. At $D=0$, the lower radius is $49/196+0.049=0.299$ pJ. The last-echo obstruction gives $49/195+0.049>0.30$ pJ. Two full drives attain radius 0.299 pJ, so the minimum is exactly 392 charged slots. There is no rounding of the strict inequality in the checker. The price excludes an existing 49-slot pilot. Its 15.3125 pJ value is a constructed center report. The description “rounded” in the historical input means a bounded-error report here, not nearest decimal rounding of either waveform. Both simulated pilots (14.410816875 and 16.125816875 pJ) satisfy its declared ±1.049 pJ box.

### Design construction and the fairness control

Convolve $(1,-1,0,-1)$ with $(1,0,-1,-1)$ to get a flat length-seven sign word. Reversing the second factor yields $(-1,0,1,2,0,0,-1)$, with the same autocorrelation. A tensor square gives the design of peak four and a companion of peak one. Two complementary sign sequences of length four modulate four copies of the companion. For any base sequence $b$, convolving the block train with $b$ multiplies the two Laurent polynomials. The complementary sum cancels all cross-block lags, including overlap between different shifts of the base autocorrelation. The resulting two full reports each have coefficient $1/8$.

An instrument restricted to signed repetitions of the peak-scaled design has an exact minimax radius of 4.784 pJ by the same proof in block coordinates. Both classes permit two 196-slot acquisitions with identical peak and error limits. The flat pair uses 196 squared-amplitude units per acquisition versus 12.25 for the restricted pair. **The entire 16-fold ratio depends on being allowed to spend more squared current.** At a common cap of 12.25 the unrestricted radius lies between 4.052 and 4.196 pJ with the original length-dependent error. Under a fixed 1.196 pJ acquisition error, both optimal radii equal 4.784 pJ. The [shortest tied plan](../results/work/controls.json) takes a single 49-slot reading. A [second control](../results/work/parity.json) also matches the complete cost and exposure. Divide each of the two full coded drives by four and give both reports weight two. Each drive has 196 slots and squared sum 12.25, as in the replay pair. Each estimator now has radius 4.784 pJ. The result is a tie even after matching total squared current and acquisition time.

The primary example has $K=16$ and sensitivity 9 pJ per ohm. For small allowances the exact radius is $0.299+9D$. At $D=1/9000$ ohm the margins touch and even unlimited observations cannot separate them. A numerical difference on a deliberately tight margin does not establish practical resolution at that scale. With a listed menu and a 2 pJ margin, exact costs at 1/8, 1/6, 9/50 and 1/5 ohm are 49, 196, 392 and infinity.

## 5. A mechanism outside the assumed amplitude range

Let the extra series voltage be zero whenever $|i|\le I$. Beyond the band, assume a monotone incremental slope bounded by $K_s$ ohms. The passive odd dead-zone law $v(i)=K_s\,\operatorname{sign}(i)(|i|-I)_+$ attains the maximum work. No drive that remains entirely in the allowed range detects it, even with perfect terminal voltage data. For slot amplitude $a=|x_i|>1$, integrate a triangular pulse over its two linear sides. The extra work is

$$
3\kappa K_s\int_{1/a}^{1} au(au-1)\,du
=\kappa K_s\frac{(a-1)^2(2a+1)}{2a}.
$$

At most six slots of magnitude two and one slot of magnitude four contribute for the example, for a total of 1.7625 pJ per ohm. The linear readout interval is [230.274, 230.872] pJ. Explicit endpoint ports show both values are attainable. At an extra 10 ohms another circuit fits exactly the same permitted terminal histories and reaches 248.497 pJ. The 245 pJ claim can no longer be verified. The maximum slope justified by this evidence for the original demand is $28256/3525$ ohms. At 10 ohms a common amplitude multiplier of 0.9932 is the largest that passes on the stated four-decimal grid. Without a bound on excess slope that multiplier falls to 0.25. The derivation uses quadratic scaling only within the linear model, then integrates the hidden law at the actual revised amplitude. Pulse shape, duration and physical state must be unchanged.

[The endpoint proofs](../examples/work/pass/finite.json) · [ngspice comparisons](../results/work/sector) · [Program](../fork/work_stress.py)

## Relation to earlier work

Autocorrelation factorization and magnitude design are established, including [FIR design via spectral factorization](https://web.stanford.edu/~boyd/papers/magdes.html) and [root flipping for low-peak waveforms](https://pmc.ncbi.nlm.nih.gov/articles/PMC4546574/). [Golay complementary series](https://doi.org/10.1109/TIT.1961.1057620) and [amplitude-constrained synthesis for a prescribed spectrum](https://www.sciencedirect.com/science/article/pii/S000510981100478X) precede this example. So do [set-membership input design](https://www.sciencedirect.com/science/article/pii/S0005109806000574), [applications-oriented design](https://people.kth.se/~crro/pubs/rojas_martensson_hjalmarsson2011.pdf), [passivity of linear multiports](https://stanford.edu/~boyd/papers/pdf/LTI_N_port.pdf) and [sector-bounded analysis](https://services.montefiore.uliege.be/systems/grad04/megretski97.pdf). The numerical replay uses the [ngspice lossless line model](https://ngspice.sourceforge.io/docs/ngspice-44-manual.pdf).

Our candidate contribution is the combination of a finite work substitution, an independently executable circuit pair bounding every adaptive experiment, and the exact dependence of that bound on a synchronized variation allowance. The [seven-block obstruction](seven.md) addresses prices that are invisible to the elementary last-echo test. We have no priority finding for the ingredients or for their combination.

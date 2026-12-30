# One integer comparison in place of a five-leaf tree

The original C interface requires four valid codes but its split tests and nonzero coefficients already depend on just two, at 1 s and 2.5 s. The smaller interface takes those two inputs directly. The new contribution in this example is a single affine comparison with a proof that the weights are minimal on those samples. Both programs have the same two-class obligation. They can disagree when neither margin holds.

This is a worked reduction found **after** examining the earlier timing results. It shows what the instrument alphabet can change. It does not establish a rate of improvement on new devices.

## The physical question

Use [this archived pilot](../results/short/spec.json) and the [positive relaxation hypothesis](pulse.md). All numbers below are in mV. The measured reference is 4029.57 and the pilot at nominal time 0.5 seconds is 3352.58. Let \(D_k=\int h_k(x)\,d\nu(x)\), where \(h_k=1+x+\cdots+x^{k-1}\). The unknown positive measure includes resistance and drift at the two ends of the retention interval.

The nominal 8-second floor is 3200. The two **clear** classes are recorded voltages at least 3300 and at most 3100. At a combined error allowance of 5 on the pilot and target, the conditions are

\[
 671.99\le D_1\le681.99,\qquad
 P:\ D_{16}\le734.57,\qquad F:\ D_{16}\ge924.57.
\]

Each intermediate integer voltage code c is consistent when \(|c+D_k-4029.57|\le5.5\). The extra half unit is rounding. Code a occurs at 1 second and b at 2.5 seconds. The sensor must stay in its stated linear range. These assumptions are conditional, including the use of a single reference and a constant load with bounded discrepancy.

**Claim.** Every P report satisfies \(2b-a\ge3256\). Every F report satisfies \(2b-a\le3255\). This is the unique affine integer threshold of least sum of absolute weights on these two measurements, when a larger score denotes P. Both timing and number of required samples are optimal on the half-second clock.

A score at least 3256 excludes F. A lower score excludes P. A unit in the 200 mV region between P and F need not obey either implication's premise. Both branches can contain such units. A controller cannot infer the actual pass or fail from this bit alone.

## A continuous bound followed by integer cuts

**Pass.** The following polynomial inequality on the entire unit interval is the only less elementary step.

\[
 10000(2h_5-h_2)\le13751h_{16}-3751h_1 .
\]

Divide the difference by x symbolically. Its coefficients in ascending order are \(3751,-6249,-6249,-6249\) followed by eleven copies of 13751. On the left half expand in \(x^i(1-2x)^{14-i}\), and on the right in \((2x-1)^i(1-x)^{14-i}\). All expansion coefficients on both halves are positive. The [Lean source](../proofs/IntegerScore.lean) includes the integers and checks both identities. Multiplying back by x preserves the inequality even at zero.

Integrate and include the signed cost of readout errors.

\[
 2b-a \ge 4029.57 - 3(5.5) - 1.3751(734.57) + 0.3751(671.99)
          =3255.026242 .
\]

The left side is an integer. This gives the claimed pass bound.

**Failure.** Geometric increments decrease. The chords between indices 1 and 16 and between 2 and 16 give

\[
  15D_5\ge 11D_1+4D_{16},\qquad 14D_5\ge 11D_2+3D_{16}.
\]

Substitution gives \(b\le1235897/375\), hence \(b\le3295\). Separately \(14b-11a\le9452.5\), hence \(14b-11a\le9452\). Multiply the first rounded inequality by eight and add the second. Thus \(11(2b-a)\le35812\). Dividing and rounding down gives 3255. Both early rounds matter to this argument.

The proof uses the same rounding principle as integer cutting planes. The [general checker](../fork/integer_score.py) derives each bound from an inequality over arbitrary measures, rounds the integral quantity, combines cuts with nonnegative multipliers and validates the final threshold. No pole grid or optimizer tolerance is trusted.

## A lower bound on arithmetic

Three admissible networks suffice. Each row is an instantaneous drop plus a mode of the stated weight at retention x. Every reading lies in the required closed error box. The [certificate](../results/short/certificate.json) stores the exact witnesses.

| Class | Instant | Additional weight | x | (a,b) | Score |
|---|---:|---:|---:|---|---:|
| P | 609.9 | 62.1 | 0.5 | (3332,3294) | 3256 |
| P | 624.251 | 47.74 | 0.5672 | (3336,3296) | 3256 |
| F | 655.57 | 16.83 | 1 | (3335,3295) | 3255 |

For any alternative threshold \(ia+jb\ge t\), subtract the F word from each P word. Strict integer separation gives \(-3i-j\ge1\) and \(i+j\ge1\). Therefore \(i\le-1\) and \(j\ge2\). Equality in the minimum norm forces i = −1, j = 2 and t = 3256. This leaves other cost models, other sensors and approximations with occasional errors open.

## Why two readings and why now?

[The integer obstruction](../results/digital/tn10-p13/receipt.json) gives a common transcript at every available tick before 2.5 seconds. It defeats even a policy reading every one. A [different pair](../results/clock/plans/tn10-p13.json) admits the same integer code 3290 at the last tick alone. Hence no single reading by that time suffices. A two-reading rule exists. Its timing and count are exact for this clock and margin task.

When the quantization error is added to the real measurement radius but the discrete alphabet is forgotten, even the entire four-coordinate report can be common to both classes. The [relaxation witness and disjunction proof](../results/code-tree/tn10-p13/tree.json) check that difference explicitly. This does **not** make coarser sensing better than observing an unrounded reading with the original 5 mV error. It shows that widening the uncertainty interval alone can lose decision-relevant structure.

## Two correct classifiers can disagree

The [independent review](review-pulses.md) supplied an explicit test. Consider a 665.21 mV instantaneous drop with a ramp of 11.78 mV per tick. It fits the pilot. Codes (3345, 3329, 3317, 3300) at ticks 2 through 5 fit the error boxes. The original tree excludes the failure margin. The new score is 3255 and excludes the pass margin. The nominal endpoint of 3175.88 mV is in the intermediate region. Both claims are valid. This is a regression test against interpreting the two implementations as identical classifiers.

## What happened in the archive?

The actual archived samples were 3326.84 and 3303.68 mV. Rounding gives 3327 and 3304, so the score is 3281. A clear failure is excluded. The unguarded claim remained ambiguous. The measured later voltage was 3272.16 mV, in the intermediate region. No fresh pulse was performed. The inputs and permissions are from [Phillip Kollmeyer's published cell record](../data/pulse/README.md).

The [C99 implementation](../results/short/filter.h) checks the reference, pilot, sample indices and code ranges. The native test enumerates all 25,010,001 code pairs at two optimization levels on the host. This checks behavior of the compiled code against the score, independently of the separate physical proof. Run `python -m tools.short_score --native`. The checker also requires the separate original timing receipts. The formal scope is documented in [proofs/README.md](../proofs/README.md).

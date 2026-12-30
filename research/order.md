# A model-order barrier that grows with the load spectrum

This is a constructed worst case inside a **specified** modal cone. All observed real and imaginary components are bounded. The result concerns the number of additional parallel RLC sections in a series Foster representation of that cone. It does not bound the McMillan degree of arbitrary equivalent circuits. It is a candidate research result, with no claim of priority.

## The experiment

Choose \(m\ge2\) octave tones \(f_i=2^i\) Hz for \(i=0,\ldots,m-1\), each carrying a nominal 1 A RMS. A known path resistance of 1 mΩ adds \(m\) mW. The uncertain part is a series sum of positive parallel RLC tanks, all with quality \(Q\ge2m\) fixed, arbitrary centers u in the tone span and total peak weight at most \(m\) mΩ. For weight a in mΩ, the complex response is

\[
Z(f)=\frac{a}{1+jQ(f/u-u/f)}.
\]

The observed extra real parts are 0.5 mΩ with error ±0.5 mΩ. The imaginary readings are 0 with the same radius. The uncertain extra loss \(T\) in mW is the sum of real responses over the tones. The total loss limit is \(2m-1/2\) mW.

## Proposition

Every admissible network with at most \(m-1\) tanks meets the limit. An admissible \(m\)-tank network with the *same readings* exceeds it. The ratio between attainable hidden loss and the single-tank upper bound grows at least linearly with \(m\).

**Upper bound for sparse networks.** Each center is within a factor strictly less than \(\sqrt{2}\) of at most one octave. At every other tone \((f/u-u/f)^2\ge1/2\). Set \(\eta=2/(2+Q^2)\). A k-tank network has at most k exceptional tones. Each has total measured real response at most 1 mΩ. Elsewhere all tank contributions sum to at most \(m\eta\). Thus

\[
T_k \le k+(m-k)m\eta,\qquad k\le m.
\]

For \(k\le m-1\) this is at most \(m-1+m\eta<m-1/2\). The argument applies to all possible centers, including exact geometric midpoints where both neighboring tones are nonexceptional.

**Matching order.** Put one tank at each tone. At any other octave the absolute detuning is at least \(3/2\). With \(\xi=4/(4+9Q^2)\), use the same peak \(a=1/(1+(m-1)\xi)\) on all tanks. Each real sample is at most \(a(1+(m-1)\xi)=1\), each imaginary sample has magnitude at most \(2(m-1)a/(3Q)<1/2\), and the total mass is at most m. Keeping only the on-center contributions gives \(T_m\ge ma>m-1/2\) because \(m(m-1)\xi<1/2\). A single quarter-weight tank supplies a strictly dissipative passing world. Both worlds are finite passive networks.

**Scaling.** The single-tank upper bound \(1+(m-1)m\eta<3/2\), while the constructed extra loss exceeds \(m-1/2\). Therefore even a perfect one-mode optimizer can understate hidden loss by more than \((2m-1)/3\) on these inputs. This is a lower bound on a blind spot in a restricted model family. It is not a claim of runtime, experimental savings or prevalence in field data.

## Reproduction

```sh
python -m tools.octaves work/order --count 16 --quality 40 --simulate
python -m fork check examples/octaves/grid-15.json
```

For 16 tones at Q = 40, the one-tank extra loss upper bound is \(347/267\) mW. The constructive lower bound is \(3601/226\) mW. Their ratio exceeds 12.26. Even 15 tanks cannot exceed \(12031/801\) mW of extra loss, below the 15.5 mW residual budget. ngspice reproduces total losses of approximately 16.25008 and 31.94350 mW. The two circuits, constraints, [rational construction](../examples/octaves/order.json) and [simulation residuals](../examples/octaves/ngspice.json) are included.

An overly coarse starting grid with five intervals and eight exchange rounds failed to recover this counterexample. Its [certificate](../examples/octaves/grid-5.json) returns unresolved, with a loose upper bound. Fifteen geometric intervals put the octave centers on the starting grid. That establishes existence immediately. The verified upper bound separately covers the continuum and does not depend on the grid being exhaustive.

A finite moment representation can be sufficient for *a fixed finite number of channels*, as in general moment theory. This family shows why an order cap independent of the workload is unsafe here. The frequency span and Q grow with m. The result does not predict linear order growth at fixed bandwidth and fixed Q.

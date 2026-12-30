# Can a signed replay source do better than repeating a test?

The instrument can run a prescribed current block at signed gains. An experiment concatenates copies without resetting between blocks. The meter returns just one scalar, the net port work of the entire experiment. A fresh trial begins at zero state and carries a reset charge. If the port rings, an early block changes the work of later ones.

[Executable contract](../examples/work/prices/3/spec.json) · [Final proof](../examples/work/prices/3/certificate.json) · [Prices](../results/work/prices.json) · [Attacks](../results/work/seven.json) · [Lean](../proofs/Seven.lean)

## A general reduction

Write the target as $x=P v$ with $P=\|x\|_\infty$ and $\|v\|_\infty=1$. Each permitted trial is $a\otimes v$, the block $v$ multiplied successively by gains $a_0,\ldots,a_{s-1}$. The empty space within a block still counts. Its length is $m$. Any unknown stationary linear system induces another quadratic work problem on the gains, with lag coefficients $u_j$ in block coordinates. In particular $W(x)=P^2 u_0$ in the stationary case.

The physical lower bounds also lift. A line echo delayed by $j$ whole blocks contributes the scalar lag response of that line times $\kappa\|v\|_2^2$ at lag $j$. A synchronized resistance constant on each complete block has the same calibration. Thus every opposing pair used in the block proof is realized by ordinary terminated lines with integer block delays and nonnegative series resistances. There is no assumption that the unknown physical port has echoes only at block delays. The upper proof still checks **every single slot lag**.

Suppose reports have errors $\alpha+\beta m s$, and at most $n$ blocks are allowed. Two complementary sign words of length $n$ give the estimator $P^2(b_1+b_2)/(2n)$. At zero resistance variation the radius is

$$
P^2(\alpha/n+\beta m).
$$

Whenever the two center resistors fit, this is a lower bound over **every adaptive combination** of bounded-gain block tests. Each gain has magnitude at most one, so each trial's squared gain sum is at most its length. No number of independent bounded-error boxes can distinguish both resistors on the center script. For $n=1$ a single reading attains the formula. The result extends to nonzero synchronized variation via the [work bound](work.md). A repeatable deviation of resistance at individual slots contributes a worst-case uncertainty proportional to the sum of squares of the base waveform, even when the sign changes.

## Price lower bound from a programmable echo

Consider a test menu with silence or $g\le |a_i|\le1$, where $g>0$. Let $r$ be the reset charge in slots, $j\ge2$ a candidate required length, $k=j-1$, $S=\sum a_i^2$, and let $\delta$ be the smaller of half the fixed reporting error and the allowed series variation expressed as work per squared gain. Write $c=(\alpha-2\delta)/k$. Before scaling, an opposing pair can shift the measured work in either direction by

$$
\beta m S + c S + 2\delta a_0^2 .
$$

The corresponding target displacement is $P^2(\beta m+c+2\delta)$. If this is at least the requested margin, scale the entire motion by the ratio of the requested margin to that displacement. Take the center response to be $B S/P^2$ at every test. For any word with $S\le k$, the reports can coincide.

For a path costing less than $2(jm+r)$, at most one experiment contains at least $j$ blocks. Its length cannot exceed $L=\min(n,\lfloor(2jm+r-1)/m\rfloor)$. Delete exterior zeros in this one word to determine its effective span $s$. If its squared sum exceeds $k$, put a line echo at lag $s-1$. The only product at that lag is the product of the first and last active gains. Choose the echo coefficient to subtract $c(S-k)$ on this experiment, with the same scaling as above. The first echo requires magnitude at most $c(L-k)/g^2$. No higher echo has support. The other trials on this path cannot see the selected lag. When the long word needs no adjustment use zero reflection. The proof object stores a template at the maximum magnitude. The reflection coefficient varies within $[-1/2,1/2]$. The verifier checks the resistance reserve and limits earlier observations to support at most $k$ so tuning the line cannot change them. If these tests fail, this lower bound is unavailable.

A common script is a deterministic answer assigned to each possible query. A strategy can branch arbitrarily on those answers. The surviving physical pair may be chosen after the resulting cheap list is known. Every prefix of that list is attainable, so the branch cannot be dismissed as impossible. This is exactly the quantifier order in [the transcript theorem](../proofs/Information.lean).

## The 244-slot theorem

Consider any normalized target block with peak factor $P$, length $m$, a maximum of at least seven blocks and $0\le r\le m$. Assume no prior measurement, a common reset state, and actual gains equal to their commands. Every block is silent or has magnitude between one half and one. Let $B$ be the work limit and $G>0$ the clear margin. Put $h=G/P^2$ and $b=B/P^2$.

**Lower bound.** If $b\ge65h$, $\alpha\ge5h$, and $\alpha+6\beta m\ge 11h/2$ with $\beta\ge0$, then no deterministic adaptive policy costing less than $14m+2r$ can separate the two closed margin classes. The envelope may include synchronized variation as long as stationary ports are allowed.

**Proof.** Answer every test by $bS$. Perturb the zero-lag coefficient by $\pm h$. Complete the two ports by perturbing later lags in opposite directions. Both target responses differ from the limit by exactly $G$. We need the change on each experiment to lie in its error box. Call a word long if its span, including any interior zeros, is at least six. Trimming exterior zeros preserves the correlations and can only reduce the available error, so it is conservative.

A cheaper list has at most two long words. If there is one, its span is at most fourteen. If there are two, their combined spans are at most thirteen. There are only four cases.

- **No long word.** Every perturbation has magnitude at most $5h$. Two resistors suffice.
- **One long word.** Put an echo at its last lag. Choose its coefficient so the motion becomes $h\min(S,5)$. The absolute coefficient is at most $4h(14-5)=36h$, since the endpoint product has magnitude at least $1/4$. No short word sees the echo.
- **Spans six and seven.** Use lag five to reduce the change on the first word to $h\min(S,5)$. Its coefficient has magnitude at most $4h$. On the seven-block word, the lag-five correlation has magnitude at most two. Cancel the remaining change with a lag-six echo of magnitude at most $4(7h+8h)=60h$. The two lag coefficients have total magnitude at most $64h$. For each nonzero coefficient $d$ choose a line with diagonal contribution $|d|$ and reflection $\pm1/2$. The sum fits the smaller diagonal $b-h$. Higher echoes fall outside the observed spans.
- **Two spans of six.** A final trial, if present, has at most one block. For each long word fill the zeros with an arbitrary sign and replace every other entry by its sign. The sign lemma below supplies a common correction of total absolute size at most $h/2$. It bounds each six-block motion by $11h/2$. For physical realization use the forward echo cancellation recipe in [the work analysis](work.md), at a diagonal cost of at most $3h/2$. A one-block trial is unaffected.

All circuits are passive. The reporting rule is the same across the cases. Applying the transcript theorem proves the lower bound.

### Sign lemma and extension to continuous amplitudes

A sign word of length six has a vector of five nonzero-lag correlations. The 64 words give 20 distinct vectors. For any two, there are two signed coordinate selections, repetition allowed, whose sum is at least two on **each** vector. This small finite lemma is exhaustive. [The Python check](../fork/work_six.py) handles the 210 unordered pairs, while [Lean](../proofs/Seven.lean) checks completeness after a global sign normalization and verifies the directed pairs over the entire reduced library. Neither enumerates analogue waveforms.

On a true word let $u,v$ be the same two signed correlations. Every entry has magnitude at most one. Relative to its signed corner, a term with magnitudes $a,b$ loses at most $1-ab\le (1-a^2)+(1-b^2)$. A slot occurs at most twice within any one lag. Thus $u+v\ge 2-4(6-S)$. Each signed correlation is at most $S$ in magnitude by the two-squares inequality. Apply the lag correction $-h(u+v)/4$. The remaining change $hS-h(u+v)/4$ is between zero and $11h/2$ as claimed. This argument includes every allowed real gain, arbitrary interior zeros and reversed polarities.

### A matching upper construction

The initial method gave a lower price of 212 and an upper price of 276. A failed search for a universal obstruction exposed a pair of promising sign patterns, one with a silent central block. Numerical optimization suggested that a seven-block solution might exist. We discarded its approximate weights and solved two lag equations exactly.

Take $a=17,b=17,c=16,d=23$. Define

$$
e=c+(d^2-b^2)/(2a), \qquad f=(c+e)(2a+c-e)/(2d).
$$

Use $U=(a,b,c,0,c,-b,a)$ and $V=(a,d,e,-f,-e,d,-a)$. Their odd correlations vanish individually. The sixth lags cancel. The fourth-lag sum is $2a(c-e)+d^2-b^2$ and the second-lag sum is $(c+e)(2a+c-e)-2df$. Both are zero by construction. Normalize each by its own peak, $M_U$ or $M_V$. All nonzero gains are in the permitted range. The weights on the two actual reports are

$$
\frac{P^2}{\|U\|^2+\|V\|^2}\big(M_U^2,M_V^2\big).
$$

The demonstration uses $P=4,m=16,r=10,B=290,G=3,\alpha=1,\beta=0.001$ in pJ and slot units. The error per acquisition is 1.112 pJ. The resulting work radius is exactly $155085849782/51943504625$ pJ, about 2.985664, strictly below three. The lower premises hold. The minimum is therefore $2(7\cdot 16+10)=244$. This price holds at zero synchronized variation. The construction also supplies an upper bound with variation using (1). The constant-cost conclusion then requires the resulting bound to remain strictly below the guard.

[The original bracket](../examples/work/prices/3/unrefined.json) remains replayable. The separate [rational search](../tools/seven.py) finds the same small integer construction using only a short slice of parameter space. There is no claim that this pair is the unique solution, or that its estimation error is minimax. The exact result concerns **minimum charged slots to distinguish the specified margins**.

## Independent checks and limits

The [three losing portfolios](../results/work/seven.json) cost 238, 228 and 234 slots. Each one admits a passing 287 pJ port and a failing 293 pJ port. The archive contains the two networks for each portfolio and 30 numerical comparisons with ngspice. The experiment checker reconstructs the ports algebraically. The simulations are sanity checks on particular circuits. They establish neither the universal lower bound nor physical feasibility of a specified fixture.

The [price table](../results/work/prices.json) contains eight guard values. Seven have matching achievable and necessary charges, including the new seven-block case. At the remaining guard of 1 pJ even infinitely many allowed observations cannot guarantee separation under the assumed independent bounded errors. The ordinary sign-word lengths 2, 4, 8, 10 and 16 use established complementary constructions. [Golay’s 1961 paper](https://doi.org/10.1109/TIT.1961.1057620) is foundational. We do not claim to have introduced complementary sequences or waveform optimization. Priority of the exact finite price obstruction remains open.

This problem excludes continuous-time choices outside the block menu, arbitrary changes in timing, random error averaging, correlated side information and extra terminal channels. A site that can observe the internal waveform or tune a different continuous drive has a different acquisition model.

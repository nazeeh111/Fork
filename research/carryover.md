# What remains invisible to every test from rest?

[Use the checker](../docs/carryover.md) · [Computational study](../results/carryover/README.md) · [Proof scope](../proofs/README.md) · [Matched histories](revisit.md)

A voltage test at every possible current can still miss a failure. It matters which currents came first. This note fixes a previously qualified current schedule and asks whether the same evidence can justify it after admitting additional resistance that depends on past load.

## Measurement contract

The [cold decision](menu.md) supplies held, nonnegative currents $x_t$, an upper bound $v_t$ on each corresponding mean drop, and a ceiling B. At least one compatible cold response must attain the upper vector jointly. No unique circuit, topology or finite mode count is assumed. The original linear band ends at C. Before any above-band hold there is no additional resistance. All contrasts and the subsequent use have identical timing and zero initial state. A separate authorization covers the complete waveform in every arm, including conditioning. The model cannot establish this permission.

For a prefix P take $d(u)=\max(0,u^2-C^2)$. Place the most recent hold at exponent zero. Write

$$
p_P(r)=\sum_{j=1}^{|P|}d(P_j)r^{|P|-j},\qquad
s_P=\int_a^b p_P(r)\,\mathrm d\mu(r),\qquad 0\le a\le b\le 1 .
$$

The unknown probability measure $\mu$ is common to all histories. The incremental drop on the next hold of amplitude x is $xF(s_P)$. The function F is continuous, nonnegative, nondecreasing, and zero at zero. Its scale and slope are unrestricted. Normalizing the mass loses no positive finite gain because F is unknown. The extra element is dissipative since its instantaneous power contribution is $x^2F(s_P)$. A finite witness has one state per atom with update $z'=rz+d(x)$. This is a discrete constitutive hypothesis. Neither temperature nor an energy balance for a real thermal system is inferred from it.

From reset, run P followed by read current I. In separate reset arms, run P followed by zero and an equally long string of zeros followed by I. Subtract the last two final-slot means from the first. The linear tail of P cancels. The static response at I cancels. The remaining contrast is $IF(s_P)$. This needs exact repeated drives, matched offsets, correct sign, matched read and zero prehistory. Charge all three arms. Outside these assumptions reject the contrast or establish an explicit total error allowance by independent metrology. A return is **one scalar contrast** with absolute error e. The inference problem would change if intermediate drops were also observable.

Earlier in-band histories and every one-slot test from rest have $F(0)=0$. A compatible cold witness can be extended with arbitrary allowed F. If any positive slot follows nonzero stress, a compatible choice of retention gives it positive state and an arbitrarily large extra drop. That case cannot be eliminated by any number of the original one-slot tests.

## Restoring a cold witness

When a favorable calibration rules out the original upper instantaneous coefficient H, keeping H in an outer bound is conservative. It can give a fictitious adversary. For each prior observation with delivery in $[l_i,u_i]$ and voltage in $[v_i,w_i]$, let $h=\min(H,\min_i w_i/l_i)$. Derive the maximal total response using the lower convex hull through the origin, $(C,hC)$ and the points $(l_i,w_i)$, with an admissible upward continuation. The cold checker already enforces all lower constraints. The special case with exact delivery uses the secant from C.

Keep the old upper lag coefficients, replace the first coefficient by h, and demand a positive semidefinite Toeplitz completion. Check all pilot constraints again, including a **single** delivery consistent with the whole of each uncertain impulse. On success, all lag upper bounds and the instantaneous curve are achieved together. The lag contributions are bounded in this direction because scheduled currents are nonnegative. A failed attempt leaves the new price unresolved. Other contacts might exist.

## The finite alternative for an infinite model

Divide a contrast interval by the strictly positive read current. Clip its lower resistance at zero. Denote the resulting constraints by $L_i\le F(s_i)\le U_i$. Include an origin with polynomial zero and interval $[0,0]$. An empty interval contradicts the family.

**Lemma 1.** For fixed states a common monotone response exists exactly when $L_i>U_j$ implies $s_i>s_j$ for every pair.

Necessity follows from monotonicity. At each distinct state take the largest lower bound at or below that state. Every upper bound there is respected by the stated condition. Interpolate affinely between consecutive distinct states and hold the last value beyond them. This includes ties and a zero state.

For a target with current $x_t>0$ let $c=(B-v_t)/x_t$ be its remaining resistance allowance. To violate the contract add $s_t>s_j$ for each $U_j\le c$. These conditions are necessary and sufficient. If they hold, the smallest upper bound at or above the target state is strictly greater than c. That value is attainable at the target by the same monotone extension. With no such upper bound choose any finite value exceeding c and all the lower bounds. Zero-current slots require no extra test.

**Proposition 2.** For the complete list D of difference polynomials from these strict comparisons, exactly one of the following holds.

1. A probability measure makes every integral of an element of D strictly positive.
2. Nonnegative weights summing to one give a combination of the polynomials nonpositive on the entire closed interval.

Indeed the achievable comparison vectors are the compact convex hull of $r\mapsto(d(r))_{d\in D}$. A vector in its intersection with the open positive orthant supplies the first certificate. Otherwise separate the compact convex hull and the open orthant. A separating normal must be nonnegative, and the infimum against the orthant is zero. Normalization gives the second certificate. The empty list is feasible. This is classical finite-dimensional separation, also a consequence of [Sion's minimax theorem](https://msp.org/pjm/1958/8-1/pjm-v8-n1-p14-p.pdf).

Check consistency before checking a release. A single admissible spectrum proves feasibility. Each slot may use its own exclusion proof. A failed universal bound requires only one slot and one witness with the same spectrum and loss curve for **all** prior and acquired measurements.

The [generator](../fork/carryover_search.py) solves an exact finite game and adds a retention violating the candidate inequality. The [checker](../fork/retention.py) uses rational Bernstein bounds and Sturm root counts for tangencies. It evaluates a proposed spectrum or weights over the full interval. The representation theorem does not guarantee a short rational proof or termination within implementation limits. Exhaustion cannot establish a physical impossibility.

## Why separate single-mode checks can fail

Consider four holds at 3 mA on a 1 Ω cold core, with C = 1 mA and a 3.5 mV ceiling. The fourth slot has exposure polynomial $T=8+8r+8r^2$, dominating all earlier slots. With a 1 mA read and 0.04 mV error, a zero-loss reference allows a post-test resistance of at most 0.08 Ω. Every slot can tolerate $1/6$ Ω.

| Conditioning currents in mA | State at read | Price |
|---|---|---:|
| 4 | $A=15$ | 1 |
| 5, 2 | $B'=3+24r$ | 1 |
| 4, 4, 2 | $D=3+15r+15r^2$ | 2 |
| 5, 5 | $24+24r$ | 6 |

For $r\le1/2$, $A\ge T$. For $r\ge1/2$, $B'\ge T$ through one. Yet half the mass at 0.1 and half at 0.9 give means 15 for both A and B′, and 15.28 for T. Set F to zero through 15, then rise above $1/6$ by 15.28. Both cheap tests give zero exact contrast and the fourth slot fails. Checking every individual retention allows the protecting test to change with r.

For the other pair $7A+8D=15T+9$ identically. Taking means proves that at least one of the two measured states is larger than the target for every mixture. D alone fails at 0.1. Three credits suffice, and every cheaper combination has a physical counterexample. The [formal lemmas](../proofs/Carryover.lean) cover these exact identities and inequalities.

## Pricing a menu

Require every compatible zero-additional-loss reference to receive a verified answer for all errors. Every accepted profile must be sound on the enlarged class. A return equal to +e for each requested contrast fits that reference. It imposes only $0\le F(s_i)\le 2e_i/I_i$. Among all reference-compatible replies those intervals are the widest. Consequently a batch that works on this common transcript serves every reference branch.

Following the same script through an adaptive policy gives a leaf that must pass. If its distinct queries fail the batch criterion, the opposing response also fits every repeated report on that path. This contradicts soundness. The cheapest sufficient batch therefore achieves the minimum worst-case bill over adaptive policies. [Refutations of supersets](../fork/carryover.py) cover their subsets. The scope excludes persistent bias known to be shared between acquisitions, additional telemetry, or actuator errors absent from this contract.

## Designing a drive instead

Assume a fixed positive read amplitude I, fixed error e, period T, current increment q, at most L conditioning slots and peak Kq. Every nonnegative grid prefix within that envelope must be separately allowed by the declared experiment contract. The count charged here is total incremental charge, $2T(nq+I)$ for a contrast with n conditioning quanta. There are two conditioning arms and two read holds. No acquisition costs zero. An immediate decision without an acquisition costs zero.

**Proposition 3.** For n quanta, fill the last slot to capacity first, then its predecessor, and so on, leaving at most one partly filled slot. This one prefix maximizes exposure for every retention in $[0,1]$.

Sort two holds so the larger receives the larger weight. The exposure cannot decrease because d is nondecreasing. With the sum fixed, transferring charge from the smaller to the larger until a bound is hit cannot decrease exposure because the increments of d are nondecreasing. Repeatedly fill the most recent available slot. Leading zeros can be removed. [Packing.lean](../proofs/Packing.lean) proves the two-hold exchange for rational inputs.

Bisection gives the first sufficient n. Directly check its upper certificate and the opposing device for n−1. Every cheaper strategy, even if adaptive, can afford only individual tests with fewer quanta. Their true responses on this **same** opposing device are between zero and $2e$ by monotonicity. Hence the common +e responses defeat the entire cheaper strategy. If the maximum allowed prefix fails, the same reasoning covers arbitrarily many such tests. This conclusion concerns incremental charge under the specified read and grid model. It does not minimize peak power, conditioning duration, or cash price.

## Relation to existing work

Pulsed interrogation and differential measurements have a substantial history. Examples include [paired-pulse system identification](https://doi.org/10.1016/j.mbs.2009.11.010) and [dynamic on-resistance measurements](https://doi.org/10.3390/electronics10101202). Decaying RC responses are standard compact representations of thermal dynamics, as illustrated in [Nexperia's handbook](https://assets.nexperia.com/documents/brochure/Nexperia_document_book_DiodeApplicationHandbook_2022.pdf#page=62). The stress law used here is a deliberately restricted surrogate. [MINLIP](https://arxiv.org/abs/1006.4832) studies identification of monotone Wiener systems. [Nonlinear set-membership design](https://www.sciencedirect.com/science/article/abs/pii/S000510982030234X) studies bounded-error identification.

The research proposal here is to use a compulsory-service class, an enlarged soundness class, a previously frozen workload, and a pair of executable evidence formats to price a decision under these assumptions. The mathematical ingredients include established monotonicity, separation, root counting and exchange arguments. No priority claim or device validation is made.

# The experiment price of a missing mechanism

A model cap is an engineering assumption. What minimum measurement cost follows from each possible value of that cap? For a common contact, the answer can be certified on a continuum of caps, including the exact switch points.

## Physical class

A contact has an unknown common resistance \(0\le R\le R_{\max}\) and an optional ideal series inductance. At each of finitely many distinct positive tones, add the impedance of an arbitrary passive series one-port. The real correction \(h_i\) is in \([0,\rho]\), the imaginary correction in \([-\rho,\rho]\). Ideal lossless elements are allowed. By the [one-resistor construction](foster.md), every such finite table, including real zeros, is simultaneously realizable. There is no bound between tones. A material or topology restriction would change this model.

The task is \(P=b_0+\sum_i w_i(R+h_i)\le b\), with \(w_i\) nonnegative squared RMS currents. Existing real reports are on nonloaded coordinates. Intersect their error intervals with the contact range at \(\rho=0\), giving \([A,B]\) with \(0<A\le B\). Assume the imaginary pilot admits a common inductance. Write \(C=(A+B)/2\), \(P_c=b_0+C\sum_i w_i\). The requested crossing width is \(\tau>0\). Assume \(2|P_c-b|\le\tau\). This last condition is important. The unrestricted upper bound remains valid away from the center, while the matching lower witness can cease to cross the threshold.

For an allowed set S of paid tests let \(D_i(S)\) be the smallest full error diameter \(2e_{ai}\) of its real readings at i, with infinity for a missing coordinate. Repeated actions cannot improve the following branch. Let

\[
c(S)=\min(B-A,\min_i D_i(S)),\qquad
W(S,\rho)=\sum_i w_i\min(D_i(S),c(S)+2\rho).
\]

The minimization in c includes all real probe frequencies, even those carrying no operating current.

## Theorem

For \(0\le\rho\le A\), the least worst-case cost of forcing every remaining interval that crosses b to have width at most \(\tau\) is

\[
\min_{S:W(S,\rho)\le\tau}\sum_{a\in S} k_a .
\]

This holds for deterministic adaptive policies. One fixed batch attains any finite optimum. The upper certificate is valid at **every** radius. If at \(\rho=A\) the lower price already equals a radius-independent upper price, that same price holds beyond A. Impossibility at A also propagates. The checker explicitly leaves a tail open if these tests do not settle it.

**Upper bound.** The pilot restricts the contact to \([A-\rho,B]\) after intersecting with its physical range. Two worlds sharing any new real report differ in R by at most its diameter plus \(\rho\). Therefore the two values of R differ by at most \(c(S)+\rho\). At tone i their effective real responses differ by at most \(c(S)+2\rho\), and also by at most the local diameter. Multiplying by the weights and summing proves the bound for any posterior, crossing or otherwise.

**One adversarial transcript.** Answer every real query with C. Return the common feasible inductive response on imaginary channels. These reports are jointly possible in the nominal world \(R=C,h=0\). For whichever subset S has been purchased, put

\[
R_-=C-\rho-c/2,\qquad R_+=C+c/2,
\quad d_i=\min(D_i,c+2\rho).
\]

The two R values are in the physical range. At each loaded tone choose \(h_{-,i}=\rho+(c-d_i)/2\), \(h_{+,i}=(d_i-c)/2\). Since \(c\le d_i\le c+2\rho\), the corrections are admissible. Each real response is \(C\pm d_i/2\) and hence accepts the same reports. At nonloaded tones choose \(\rho\) in the lower world and zero in the upper. Their responses \(C\pm c/2\) fit every pilot and new report. Use zero imaginary corrections throughout.

The attainable task values have midpoint \(P_c\) and gap W. If \(W>\tau\) they lie strictly across b by the centering condition. No policy promising the width criterion can stop at a cheaper prefix on this branch. The opponents can depend on the prefix, while all reports were fixed in advance. The proof permits arbitrary bounded errors that can realize the stated simultaneous script. A stochastic average-case experiment can behave differently. □

## Computing and checking the entire curve

A dynamic program keeps the cheapest set for each vector of \(c\) and the loaded-coordinate diameters. Any future action updates these state variables by coordinate-wise minimum. For each state increase the common level \(c+2\rho\) until the weighted sum of the clipped diameters reaches \(\tau\). Each saturated coordinate is removed and the remaining threshold is divided by the remaining weight. The largest tolerated radius is rational or infinite. Keep only strictly increasing protection as price increases. Success at an endpoint includes equality. Work can grow exponentially with the number of independent precision levels. The code stops at 65,536 states.

[The checker](../fork/frontier.py) reconstructs the optimal curve, including all cheaper alternatives, using standard-library fractions. [Lean](../proofs/Frontier.lean) checks the shared-channel and per-coordinate inequalities, sharp correction construction, weighted aggregation and threshold crossing in rational arithmetic. [Information.lean](../proofs/Information.lean) covers the general adaptive obstruction. [Contact.lean](../proofs/Contact.lean) proves the full five-stage price result on the rational contact coordinate model, including the adaptive lower bound at every rational allowance. Physical network synthesis, extension to the reals and implementation correspondence remain separate mathematical arguments.

## Result for the contact case

| Missing impedance, mΩ | Minimum credits | Sufficient tones |
|---|---:|---|
| 0 through 1/260 | 1 | 150 kHz |
| above 1/260 through 24/325 | 2 | 16 kHz |
| above 24/325 through 11/100 | 7 | 8 kHz |
| above 11/100 through 3/20 | 9 | 8 and 16 kHz |
| above 3/20 | 12 | 8 and 80 kHz |

For the last row, the direct batch limits the width to 3.12 mW at every radius. At 1 mΩ the most informative lower-price batch costs nine credits and leaves 10.8 mW, with explicit network losses 224.7 and 235.5 mW around a 230 mW limit. The [price certificate](../results/contact/frontier.json) and [SPICE replays](../results/contact/separation/replay.json) expose those numbers. The different prices arise from different assumptions on the same readings. This is not a comparison against a weaker algorithm or an observed financial saving.

## Scope of the contribution

As with [noisy optimal recovery](https://doi.org/10.1016/j.jco.2018.12.001), the hard branch explains the lack of adaptive advantage. The centered box case has a symmetry, so a general separation between adaptive and fixed designs is not claimed. The particular candidate result is a closed price curve for this interconnection, simultaneous realizability by a passive network, and exact switching certificates. Neither novelty nor applicability under out-of-band passivity violations has been established.


## Boundary checks after the initial review

The first 14 evaluations of the generic solver missed the nine-credit interval. [Nine additional checks](../results/critical/summary.json) cover every exact switching radius, a millionth of a mΩ above each switch, and 1/8 mΩ. All returned the correct fixed price, and eight gave a matching adaptive lower bound. At 0.150001 mΩ, the finite pack only established an adaptive lower bound of seven. The constructive theorem gives twelve. This is a gap in the generic search, not a counterexample to the theorem.

## Export to the ordinary checker

The [price compiler](../fork/contact.py) turns a fixed-radius solution into an ordinary `fork.certificate/1`. For the claim extrema it puts the total current-squared weight on the active upper or lower pilot wall, using a block cap when that wall is the physical limit. For the two-world proof, pay for the direct overlap inequality whenever it controls a target's diameter. Sum the remaining weights and put that price on the tightest common overlap, or the two pilot walls. The remaining coefficients are affine and their outward bounds are exact at interval endpoints. The receipt contains actual rational prices and caps, not these instructions.

For the lower bound, enumerate inclusion-maximal cheaper subsets. The common script in the proof provides two concrete models for each subset. Every cheaper strategy's terminal set on that script is a subset of some listed set. The general checker reconstructs the hitting problem, selected action cost, physical feasibility and simultaneous adaptive obstructions.

```sh
python3 -m fork frontier results/contact/receipt.json --radius 0.150001 --proof-out work/tight.json
python3 -m fork expand-check results/contact/receipt.json work/tight.json --radius 0.150001
```

This closes the 7-to-12 lower-bound gap at 0.150001 mΩ. [All 23 probe cases](../results/compiled/summary.json) have matching adaptive and fixed costs under this construction. The exported proof checker uses neither `frontier` nor the compiler. The generic proof limit is 512 opponent pairs. To keep enumeration bounded, export is restricted to menus with at most fourteen eligible tests. The analytic price curve uses precision states and can accommodate larger menus.

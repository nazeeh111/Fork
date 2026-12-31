# Formal scope

The sixteen Lean 4 files require only `Std` and each other. Run `python -m tools.verify_release --examples --lean` to compile them in dependency order with a temporary module cache. The direct command `lean proofs/Information.lean` checks the general theorem. The toolchain pin is [lean-toolchain](../lean-toolchain). Each file prints the axioms used by its main results. The tested proof set uses the standard Lean principles `propext`, `Quot.sound` and, on some files, `Classical.choice`. No admitted theorem or additional axiom is used.

| File | Checked | Boundary |
|---|---|---|
| [Carryover.lean](Carryover.lean) | Feasibility of monotone finite boxes, exclusion by positive averaging, differential cancellation, two pure tests and the mixed-mode failure. | Rational algebra and a supplied positive linear functional. Continuous separation and numerical search remain separate. |
| [Packing.lean](Packing.lean) | Monotonicity, increasing differences and a two-slot optimal exchange for the clipped squared stress. | The iteration over all prefix lengths and bisection are described mathematically. |
| [History.lean](History.lean) | Transfer to a dominated history, the adverse lift through an upper set and the least compatible monotone lower response. | Assumes the history order and error bounds. The cover graph, physical realization and laboratory inputs are separate. |
| [Reset.lean](Reset.lean) | Common-script policy lower bound, transfer condition and scalar delivery-error inequalities. | The physical hull and the lab contract are separate. |
| [Calibration.lean](Calibration.lean) | An integer prefix induction, missed deadline, convex chord bound, midpoint overlap and the two-error calibration inequality. | The electrical reduction, price search and all-peak theorem are separate mathematical and executable arguments. |
| [Shape.lean](Shape.lean) | Capping and trimming rational concave responses, a common transcript, and the equivalence of one separating sensor and adaptive success. | Requires the named historic contacts, channel order and timing assumptions. |
| [Domains.lean](Domains.lean) | Necessary and sufficient fault-domain counts for arbitrary policies under informative and silent channel semantics. | Physical independence of the chosen groups is an external assumption. |
| [Work.lean](Work.lean) | Rational response identities and error estimates for bounded experiments and the last-lag obstruction. | Existence of the physical ports and the relation of the work meter to the algebra must be established separately. |
| [Seven.lean](Seven.lean) | Signed six-block coordinate lemma, continuous reduction under deficit bounds, explicit seven-block identity and strict guard test. | Does not formalize the physical case split, line realization or the full acquisition theorem. |
| [Information.lean](Information.lean) | Lower bound against every deterministic branching policy following a common script. Strong induction through the policy datatype, fixed-batch sufficiency, and optimality from a witness pack. | Worlds, reports, opposing pairs, validity and cut coverage are supplied. It does not validate numerical inputs. |
| [Contact.lean](Contact.lean) | Full five-stage minimum-cost theorem on the rational drive-contact coordinate model, for every nonnegative rational allowance and every deterministic adaptive policy. | Physical realization, mapping to readings and extension to real-valued worlds are mathematical arguments outside the proof. |
| [Cones.lean](Cones.lean) | Linear bound, infeasibility, sensitivity to omitted mechanisms and discrepancy lower bound for any finite positive rational support, over arbitrary mode and constraint types. | Pointwise inequalities are premises. Extension to general measures uses the ordinary integration argument in the report. |
| [Frontier.lean](Frontier.lean) | Shared-report inequalities, sharp correction construction and weighted aggregation over rational coordinates, including the threshold crossing. | Interconnection, physical realizability, dynamic program and real-valued extension are outside the file. |
| [Stream.lean](Stream.lean) | Bounds between consecutive sample times using an adjacent secant, directed rounding, the common-transcript obstruction even with free arbitrary reads and the signed-filter error guarantee. | Rational algebra is mechanized. The concavity of each physical relaxation, mapping from a dual certificate and error model are premises or separate arguments. |
| [IntegerScore.lean](IntegerScore.lean) | The two-reading score at 1 s and 2.5 s, exact global polynomial inequalities, lifting to arbitrary finite positive rational networks, integer implications and the uniquely smallest affine integer threshold from three feasible words. | The earlier timing obstruction and digital single-sample pair are separate machine-checked Python certificates. No claim that Lean verifies the archived data, clock, compiler or sensor. |
| [Shunt.lean](Shunt.lean) | Rational equivalence of the one-tone robust half-plane inequality and the shunt rule. The two resistance endpoints and a maximum absolute reactance suffice. | It assumes positive resistance and nonzero reactance. The extension to real impedances follows the algebra in the report. |

The exact optimizer checker is a separate Python implementation. No claim is made that the Lean kernel checked the electronics, the complete software, or a real-world property.


## Contact theorem units

Subtract 16.5 mΩ from every reported real impedance and multiply by 100. In these coordinates the source contact lies between -1650 and 550 and each pilot admits [-40,40]. A nonnegative series allowance r expands the admissible lower base to -40 - r, subject to the component range. Action costs are 7, 5, 2, 3 and 1. Their corresponding radii in the scaled coordinates are 12, 12, 8, 10 and 15. The loss **above** the 230 mW limit in hundredths of mW is `10 + 9a + 4b` where a and b are the two centered target coordinates. A material pair has a gap above 400 in those units.

`Fork.Contact.minimum_cost` handles r = 100ρ. Its switching tests are `13*r ≤ 5`, `13*r ≤ 96`, `r ≤ 11` and `r ≤ 15`. The price is a minimum over all branching strategies, including repeated tests. Each lower bound follows an all-zero centered transcript. For large r the witnesses use at most 20 units of added impedance. This avoids assuming a negative total contact. Upper policies may ignore the imaginary part. All lower worlds can use a common admitted lead and purely real added samples. Therefore recording the imaginary part does not reduce the hard-branch price under the stated ideal model.


## Integer score units

The [worked derivation](../research/score.md) uses mV. In Lean the model response D uses hundredths of a millivolt, but the observed codes a and b are whole millivolts. The filtering theorem holds for all integer inputs satisfying the response and error equations, even without a range cap. The C implementation checks codes in [0,5000]. The example permits no early reading before the pilot, and the two additional readings are tied to their particular time indices.

The two global polynomial identities in `IntegerScore.lean` are decomposed into degree-14 forms with nonnegative coefficients, multiplied by x. The kernel checks those identities and the three necessary input words by exact arithmetic. The executable score replays independently in `python -m tools.short_score --native`.

## Reset measurements with uncertain delivery

[Reset.lean](Reset.lean) gives a policy argument for an arbitrary type of input actions, physical worlds, readings and decisions. `common_branch` follows one realizable reference script and extracts a single design common to every survivor, with both a credit and a trial limit. `collapse` reduces the existence of an adaptive strategy to the existence of a fixed list under a stated transfer hypothesis. `discrepancy` and `transfer_cap` control the effect of uncertain delivered and reported currents. `shared_return` constructs a common report given an intermediate-value premise on one delivery interval.

[The electrical argument](../research/menu.md) supplies the hull transfer, the crossing property for piecewise linear curves, and the physical meaning of the survivors. The Lean statements do not establish those hypotheses or verify the implementation. The executable checker tests the schedule, fitting deliveries, exact integer inequalities and the cover of cheaper sets.

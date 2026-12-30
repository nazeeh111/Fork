# Review of instrument choices and recorded waveforms

**The first review failed the timestamped workflow.** A second review reproduced the corrections and returned **WARN** on the wider file interface. Both reviews were read-only and from the same model family as the authors' assistant. The reviews examined 63 and 31 pinned files respectively. The machine-readable [audit history](../EXPERIMENT_AUDIT.json) keeps the prior verdicts with their scopes.

## Why the first failure matters

A user supplies a fixed upper bound on meter error when asking what to buy. A waveform can give a much smaller uncertainty after purchase. The interim implementation passed the centers of these tighter intervals into the fixed-error interface, losing information the checker should have enforced.

An exact 2.99 mA capture was admitted against a required minimum of 3 mA. The check then released a schedule requiring 3 mA. The issue was consequential even at that small difference. A steep rise immediately above 2.99 mA could make the schedule fail. An exact pair of valid readings also received a false counterexample. The opposing curve did not intersect both observed intervals.

### Corrections and reproduction

- The [reducer](../fork/scope.py) now preserves the exact common current interval and every slot's voltage interval, including unequal pilot widths. Centers and outward display errors are still available.
- The [posterior check](../fork/meter.py) intersects the measured current interval with the permitted delivery interval and tests the acquired voltage box. It constructs an actual current and voltage consistent with each measured interval on its proposed curve.
- The 2.99 mA return now stops as inconsistent with all three credits and six slots charged. No profile is exported. Exact readings of 2.1124 and 3.2248 mV at 2.03 and 3.06 mA now verify a peak at most 3.58 mV. A separate test checks the opponent against every acquired rectangle in the generated loss case. [Executable regressions](../tests/test_scope_boundaries.py)
- The original six-rail comparison used declared fixed tolerances. Its [96 decisions](../results/reset/orders.json) and [costs](../results/reset/summary.json) reproduced without change. The 62 imported, simulated voltage traces represent 48 distinct waveform digests. The new replay enforces all expected keys, containment, the reported maximum width and matching reductions for identical waveform bytes.
- The original execution order was recorded locally. The two-network rerun validated the complete decision digest before testing, recorded the start, required the same digest afterward and reproduced all 32 numerical records. This cannot establish independent prospective custody.

## What the second review caught

The raw manifest path now checked the original bytes. A separate ordinary JSON file could still embed its own alleged reduced intervals. This let a wider forged current interval pass if the decision was checked solely against that file. Also, rounding the upper endpoint of a pilot for display could reject an exact in-band amplitude.

Ordinary files and JSON-line requests now reject self-supplied waveform intervals. The raw workflow retains the original descriptors when it emits a new return template. It can mix an ordinary operator report with an independently replayed waveform. The original waveform must be available at the next replay. The checker uses the validated exact upper current when testing the linear band. [File tests](../tests/test_manifest_gate.py) include the widened interval, a modified raw record, mixed returns, exact 1 mA and nearby values on both sides of the boundary.

The low-level Python API still assumes its caller supplies trusted data. Checking an expanded in-memory record establishes a result conditional on those intervals. A waveform-backed check needs the raw manifest, independent instrument authority and the original bytes.

## Scope of the evidence

The reviewers reconstructed the stored prices, nominal returns, feasibility checks, price plateaus and both hypothetical controls. They did not independently operate a simulator or laboratory or rerun the optimizer. The triggers for the two last warnings were repaired after their assessment and covered by local regression tests. No external reproduction is claimed. The [delay study](../results/reset/README.md#what-prevented-a-guarantee) is retrospective.

The complementary meter example, irregular CSV generator, exact proof tests and timing perturbations are synthetic. The circuit voltages are simulations. Agreement of replay digests is an internal consistency check. No newly measured physical voltage is an evaluation target in this part of the project.

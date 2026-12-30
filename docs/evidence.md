# Reading and checking a Fork result

Every certificate has an input snapshot, a proof and a derived result. Use four externally supplied inputs when auditing a design change. A digest binds files for reproducibility. It does not establish authorship, instrument calibration, or that the snapshot describes a particular physical unit.

```sh
python -m fork check results/rail/receipt.json \
  --design examples/rail/design.json --claim examples/rail/claim.json \
  --evidence examples/rail/evidence.json --budget examples/rail/budget.json
```

The command runs with Python 3.11 or later and no installed numerical packages. The source of the checker is [fork/check.py](../fork/check.py). The main proof routines are [proof.py](../fork/proof.py), [poly.py](../fork/poly.py), [model.py](../fork/model.py), [ports.py](../fork/ports.py) and [cover.py](../fork/cover.py). The search code and simulator have no privileged path into the verdict.

## Time-domain proof chain

The following schemas supplement the original four-input impedance question. See [an exact replay](trace.md) and [the end-to-end verifier](../fork/qualification.py).

| Envelope | What the independent check binds |
|---|---|
| `fork.trace/1` | Held-current load, pulse history, operating band, voltage tolerance, readout geometry and fixture constraints. |
| `fork.trace-proof/1` | SHA-256 of the expanded job, physical witness parameters, whole-interval inequalities, lower attack and any issued drive. |
| `fork.trace-observation/1` and `fork.trace-update/1` | Parent, actual delivered currents, complete charge, remaining budget and changed history. |
| `fork.retime/1` | Original certificate, deferral, grid, deadline, charge-preserving transfers and latency obstruction. |
| `fork.calibration/1` | Maximum reference kernel, lower witness, contact indices, insufficient cheaper exposure and contingent waveform. An alternative integer proof covers ringing lags. |
| `fork.calibration-reading/1` | Qualification price receipt, delivered current, mean drop and provenance. An abort document retains cost without clearance. |
| `fork.qualification/1` | Hashes of the submitted job, requirements and optional reading, plus the three independently replayed proofs and derived status. |
| `fork.work-plan/1` | Net-work question, calibration witness, trial weights, full lag cancellation, resistance sensitivity and cost bounds. |
| `fork.shape-certificate/1` | Historic boxes, sharp endpoint curves, price proof or a conflict and least common error increase. |

The canonical byte encoding uses sorted JSON names with compact separators, Unicode encoded as UTF-8 and a final newline. Convert fractions to reduced rational strings. Fractional JSON tokens from files are retained as decimal strings by the reader. Use `fork.io.encode` and `fork.io.sha` to avoid differences in serialization. The checker enforces field sets and re-derives the decision. No signature or instrument authenticity is implied by hashing. Reject unexpected metadata and require the externally trusted input files, calibration record and budget. Protect the source document against substitution separately.

A positive final status on a scheduled revision applies to the returned waveform and the specified time horizon. An intermediate plan labeled `request` means a proposed observation could justify the workload under the declared acceptance requirement. It is never equivalent to a verified load. In calibration, `counterexample` denotes an adverse compatible extension and `insufficient_range` refers to the allowed peak. The table below applies to the original four-input loss verifier.

## Decisions and process exit codes

| `result.status` | What was established |
|---|---|
| `verified` | There is a feasible system. All admissible systems meet the non-strict limit. |
| `falsified` | There is a feasible system. Even the certified lower bound exceeds the limit. |
| `ambiguous` | Two feasible systems make opposite predictions. |
| `counterexample` | A failing system is known. Existence of a passing one remains open. |
| `inconsistent` | No system in the declared family fits all accepted readings. |
| `unresolved` | The available proofs do not decide. Work limits can cause this. |

A successful check means the conclusion follows, including an inconclusive or negative conclusion. `check` and `verify` normally exit 0 for any accepted result. `--gate` returns 1 unless the bounded result is verified. `--passive-gate` requires both the bounded decision and a source-assumption removal check for an impedance loss claim. The latter still assumes a passive stationary port, the declared load and error model. Invalid input, a failed proof or an unavailable required dependency returns 2.

A narrow passing interval is unsafe evidence if the supplied class is wrong. The [board 07 regression](../results/escape/summary.json) demonstrates exactly this failure. A nominal pass accompanied by a passive ambiguity calls for a better justified bound, a measurement or a redesign. Avoid releasing unsupported devices by equating a valid receipt with a verified design.

## Formats

Inputs are ordinary UTF-8 JSON objects. See the [rail case](../examples/rail) and [independent thermal adapter](../integrations/thermal.py). Rational numbers may be integers, decimal strings or fractions like `"7/50"`. For protocol messages the reader keeps JSON fractional numbers as their original decimal strings. Prices are positive integers, in one user-defined unit. A zero total budget is allowed. Duplicate keys, nonfinite numbers, repeated tone names, unsupported fields, duplicate tests and negative error radii are rejected. Give a name to every channel and action. There is no file inclusion, expression evaluation or device transport in the agent protocol.

| Input | Required content |
|---|---|
| `fork.design/1` | `id`, one `condition`, nonempty `assumptions` and a `plant`. Names and units are case sensitive. |
| `fork.claim/1` | `kind`, upper `limit` and positive `resolution`. A linear claim also names a `unit`, `weights` and optional `offset`. |
| `fork.evidence/1` | Same `condition`, `source`, `reference`, arrays of `observations` and paid `trials`. Initial pilots are sunk costs. |
| `fork.budget/1` | `unit`, total `limit`, and `actions`. Each specifies `id`, `cost`, `error` by named channel, `permitted` and a `reason`. |
| `fork.certificate/1` | `inputs`, `input_sha256`, `proof`, `result` and `certificate_sha256`. |
| `fork.request/1` | Proposed test, parent digest, source, condition, price, component errors, review note and any one-port frequencies. |
| `fork.observation/1` | Same parent digest, condition, source and action, plus `values` for all and only the requested channels, a `reference` and `acceptance`. |

Every object contains the corresponding `format` string. Budgets reserve no implicit follow-on purchases. The allowed list excludes previous tests and forbidden actions. A trial has `action`, values and reference. It inherits the exact price and radii of the menu entry. A physical trial also requires approval metadata.

### Physical coordinates

The one-port plant uses `tones_hz`, `load_rms_A`, optional `series_mohm` and ordered mechanism `blocks`. Each block has a unique `id`, mode, nonnegative integer stage and positive cap. At least one block has stage 0. Individual masses are nonnegative and total block mass cannot exceed the cap. There is no limit on mode count in the mathematical class. The *witness format* has finite limits.

- R has weight in mΩ. L has weight equal to the reactance in mΩ at 1 kHz. C has weight equal to the magnitude of its reactance in mΩ at 1 Hz.
- RC and RL are parallel sections with pole frequency drawn anywhere in `pole_hz`. RLC has a center in that range and a positive fixed `Q`. Weights are peak or asymptotic resistances in mΩ. Blocks combine in series.
- `<tone>.re` and `<tone>.im` are the real and imaginary parts in mΩ with positive time convention exp(+jωt). The known series resistance is additional to these measurements. The loss functional uses squared RMS currents and distinct tones.
- In a `rational` plant each kernel is `[numerator, denominator]` with polynomial coefficients in ascending powers of a latent variable in `span`. A missing channel contributes zero. A positive denominator must be proved across the whole interval. A single group may describe a distribution over uncountably many mechanisms.

### Proof records

The prefix entries test nested sets of blocks. The `max` record tries to maximize the task, and `min` maximizes its negative. A `witness` contains one list per world. Each list contains triples of block ID, latent coordinate and weight. The atom arrays in `result.witnesses` are derived from the proof. Their tabulated channels are display values. Reconstruct with `Model.validate` for exact values. The `gap_upper` fields bound possible improvements on the witness, in task units.

A `bound` supplies nonnegative constraint prices, one cap per group per world and an exact upper value. The checker reconstructs the linear combination and verifies sign after clearing the positive denominator. An `empty` proof uses zero objective and strictly negative upper value. This prevents a proof by vacuous truth. The program checks both the point and the bound when both exist.

`portfolio.opponents` records feasible material crossings. `selected` is a sorted batch and `separation` contains the two-world upper or contradiction proof. The checker independently constructs the finite hitting-set problem. A cheaper adaptive policy is excluded only by the separate common-report argument. A passing width test may leave the literal binary claim open. `identify` addresses the latter question exactly for strict convex crossings.

### Canonical bytes

`fork.io.encode` normalizes fractions and finite floating inputs to strings, preserves integers and booleans, sorts keys, writes UTF-8 without ASCII escaping, uses compact JSON separators and appends one newline. The input digest covers `inputs`. The certificate digest covers the complete object except that digest field. Files are created exclusively. A byte-identical retry preserves the original. Different bytes require a new path. Never treat self-hashing data as a signature or an independent timestamp.

The extra passive stress tests have separate formats and bind to the parent's digest. Run their matching `*-check` command against the original parent. For a model expansion, pin the new radius and the parent. A hardening artifact includes the revised load and the additional component allowance. Verifying the revised load alone loses that extra assumption.

## Practical limits

A generic plant allows 100 channels and 32 blocks. An impedance input allows 50 tones and 24 blocks. There can be 32 named tests. A series expansion adds two blocks per tone and must fit the generic limit. Direct polynomial checks have degree and subdivision limits. The bounded planner can exhaust its rounds. Its fixed and adaptive lower bounds may remain useful. A missing result or incomplete plan never implies safety. Materializing strictly damped passive examples is optional and restricted to 18 tones. For larger measured panels the one-resistor LC construction is separate.

Run locally under a resource limit for untrusted work. The exact arithmetic checker has finite schema bounds but it is not designed to defend a public service against resource exhaustion. The CLI accepts filesystem paths chosen by the operator. The line protocol accepts values only. The only subprocess for a measurement is the explicit offline numerical simulator.


## Reset purchase and deferral contracts

The `fork.reset-plan/1` receipt binds the expanded job, requirements, offer list, any `fork.reset-returns/1` record, earlier proof, selected offer mask, failed supersets and result. Test bits follow the eligible offers ordered by cost then identifier. They never include disabled instruments. The decision digest is separate from the measurement source. A price with no request can mean that the listed menu or budget is insufficient. Only `status = verified` supports an exported revised profile.

A raw return manifest (`fork.scope-returns/1`) is expanded from the actual CSV and metadata again on replay. `acquired` carries the common pulse interval and individual slot bounds. The decision cannot use the looser instrument contract in place of those boxes. The displayed central values are for exchange. The exact intervals restrict the electrical witnesses. Sensor response plausibility at times within a slot remains an experimental assumption.

A `fork.delay-cost/1` document binds the same three inputs and certifies the endpoints of constant-price intervals. It describes hypothetical design changes, has no gate or measurement order, and grants no authority. A changed delay invalidates the old input binding. See [the meter and latency contract](meters.md) for examples.

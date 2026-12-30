# Import a sweep

Use a raw file and a separate capture specification. Provide exact frequencies. The importer never samples a neighbor and never extrapolates. A pilot must be the only data available in the acquisition process before the first forecast. A public example cannot enforce this separation on its own.

```sh
python -m fork capture examples/rail/design.json examples/capture/rail/pilot.s1p \
  --spec examples/capture/rail/capture.json --out work/s1p-evidence.json
python -m fork capture examples/cell/design.json examples/capture/cell/pilot.csv \
  --spec examples/capture/cell/capture.json --out work/bit-evidence.json
```

The [first input](../examples/capture/rail/pilot.s1p) is a simulated 50 Ω reflection file. The second (`examples/capture/cell/pilot.csv` after [local restoration](reproduce.md#restore-the-archived-studies)) is a real published BIT-EIS pilot. These examples test both parsers. No reference to calibrated real S parameters is implied.

## CSV

The header must be `frequency_hz,re_mohm,im_mohm`. Do not interchange imaginary values and negative imaginary plotting coordinates. The declared uniform error includes calibration and fixture uncertainty. The importer bounds its own decimal rounding in addition.

## S1P

The adapter accepts the one-port S-parameter real/imaginary subset of [Touchstone](https://ibis.org/touchstone_ver2.0/touchstone_ver2_0.pdf), one increasing positive frequency per row, with an explicit option line like `# MHz S RI R 50`. Comments start with `!`. It rejects magnitude/angle, decibels, two-port files, keywords, duplicate frequencies, missing units and unsupported formats. Convert other files with a trusted RF tool and document the reference plane and conversion error.

For complex reflection g and real positive reference impedance R in ohms use \(Z=1000R(1+g)/(1-g)\) mΩ. A certified complex-disc reflection error δ and \(d=\max(|1-\Re g|,|\Im g|)>\delta\) give the component bound

\[
|\Delta Z|\le 2000R\delta/[d(d-\delta)].
\]

This follows by subtracting the fractions and applying the triangle inequality. Add it to the separately stated absolute `systematic_mohm`. A perturbation disc that cannot be separated from the pole using this conservative test is rejected. A nominal 50 Ω reflection measurement can be uninformative for milliohm impedances. The user must establish an appropriate fixture, de-embedding procedure and uncertainty model.

## Acceptance

A `fork.capture/1` object specifies the exact source digest, condition, provenance kind, reference, encoding, pilot tone IDs and systematic allowance. S1P also requires `reflection_disc`. For a physical sweep, `approval` must contain a local permission reference, calibration reference, raw file digest and true quality flag. These are operator attestations. The reader verifies file identity and schema only. It cannot authenticate the operator, inspect a laboratory or infer consent from equipment access.

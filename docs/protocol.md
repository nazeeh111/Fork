# Independent coupon trial

**Status.** Protocol for a qualified laboratory. No experiment was run for this release. The [starter files](../examples/coupon-template) contain no readings and disable every acquisition. Fork does not connect to hardware. The laboratory owns sample selection, safety approval, operating limits, data permission and release. If any of these are missing, stop the physical trial.

## Question and endpoint

Can an outside robotics or hardware group use one recommendation to improve a prediction of a withheld terminal quantity on a drive interconnect? Use an unpowered passive contact coupon representative of a prototype, completely separated from batteries, converters, stored energy, motors, loads and all other sources. Nothing in this protocol authorizes energizing a production rail. Follow the analyzer and fixture manuals and the local laboratory's isolation procedure. Do not extrapolate to a vehicle or live pack.

The primary response is the functional of two independently withheld, small-signal real impedance readings

\[
y = 9 (1.2 + \operatorname{Re} Z(8000)) + 4(1.2+\operatorname{Re} Z(80000)).
\]

The measured Z is in mΩ. The result is in mW for a **hypothetical** spectrum of 3 and 2 A RMS with an additional 1.2 mΩ series element. **Do not apply those currents.** They are numerical weights. A result on this proxy cannot establish loaded power, temperature or stability. A separate, lab-approved instrumented experiment is necessary for those claims.

The pre-registered point predictor is the midpoint of the reported enclosure. Compare absolute error before and after the paid test on the same held-out response. Count a robust improvement only if the smallest possible reduction over the target error interval is strictly positive. The reduction is monotone in the target, so testing both endpoints suffices. Also report both interval widths, classification at 230 mW, wrong passes and rejections, per-test seconds, total seconds, failed acquisitions and any unusable rigs. Retain undecided or inconsistent outcomes. Do not select the best repeated attempt.

## Roles and source control

1. The custodian assigns opaque coupon and fixture IDs. Use a complete held-out coupon and remount group, never a frame or repeated reading split. Keep production labels, drawings and reference component values unavailable to the selector. Predefine the split across suppliers, temperatures and fixtures. Include at least one genuinely new configuration when testing transfer.
2. A local operator documents the scope of permission, responsible institution, data retention deadline and redistribution restrictions. Store source files and attestations outside a public checkout under local access control. No customer identifier, photo, serial number or raw acquisition is sent to a service. File hashes are still potentially identifying. Permission for local computation does not confer publication permission.
3. A designer fixes the claim and menu before the target is observed. The custodian retains time-stamped copies of the complete inputs, calibration records, cost schedule, both predictions and target release. Record the release package digest and interpreter version. Independent custody establishes order. Self-hashing files alone do not.
4. Have a second reader independently check the permission, coupon identity, condition, instrument range, calibration residuals, claim and proposed action. Local hardware approval and an operator's stop take precedence over a machine request.

## Reference acquisition recipe

Use a calibrated four-terminal-pair analyzer covering 200 Hz through 400 kHz, for example a Keysight E4990A and a compatible direct four-terminal fixture. Use the manufacturer's [fixture-specific calibration table](https://helpfiles.keysight.com/csg/e4990a/measurement/calibration/settingappropriatecalibrationmethod.htm), [fixture compensation procedure](https://helpfiles.keysight.com/csg/e4990a/quick_start/measurement_example/fixture_compensation.htm) and [specified signal ranges](https://www.keysight.com/zz/en/product/E4990A/impedance-analyzer-20-hz-10-20-30-50-120-mhz.html). The settings below define a proposed study. They are not an instrument accuracy claim.

1. Before contact, the responsible operator verifies the isolated, unpowered state under the local safe procedure. Use the fixture appropriate to the contact geometry. Warm up according to the manual. Fix the contact geometry, cable routing, analyzer range, measurement speed, mounting procedure and indicated test current. Disable DC bias. Use only a locally approved small-signal setting. The proposed nominal analyzer current is 1 mA RMS, subject to the operator's range, uncertainty and fixture review. If the instrument cannot achieve the required resolution here, register wider errors or stop. Do not increase excitation to rescue a forecast.
2. Work at an initial room condition of 23 ± 1 °C. Record the actual temperature and humidity, seating method, clock, operator pseudonym, instrument and fixture IDs, firmware, compensation method and all settings. Wait until the coupon temperature changes by less than 0.2 °C over five minutes. Keep it within 0.5 °C of the recorded value for the entire trial or invalidate it. These are protocol controls, not material ratings.
3. Apply the required open/short and any load or port correction at the actual measurement plane. Validate the setup using an independently characterized four-terminal low-resistance standard, with a complex reference at all eight tones, then remount the standard twice. Do this before and after the coupon. A DC calibration alone cannot establish high-frequency impedance. Acquisition times for standards and pilots count in the total.
4. Before observing a held-out coupon, specify an absolute real and imaginary radius for each tone. Add the applicable instrument and reference uncertainty bounds, the largest absolute standard residual across remounts, the predeclared drift allowance and a justified bound for model and fixture mismatch. Use the full sum rather than subtracting terms already covered unless the calibration gives a documented combination rule. Repeated observations estimate scatter, not a deterministic guarantee. An empirical allowance remains an assumption. Distinguish a coverage interval from a hard bound. If the initial budget cannot support a useful claim, record that fact.
5. At each authorized point acquire 10 consecutive complex readings after settling, at the frozen speed and current, recording actual frequency and status. Use the median of each component. Do not divide a worst-case radius by the square root of ten. Reject an overload, instrument error, failed compensation, changed range or temperature excursion. Predefine a replicate scatter limit per component. If the spread, repeated standard residual or post-trial drift exceeds the registered bound, label the whole trial invalid and retain the logs.
6. Record pilot measurements only at 200 Hz, 1 kHz and 400 kHz. The paid menu may include 16 kHz, 35 kHz and 150 kHz. Both 8 kHz and 80 kHz remain inaccessible to the selector. Record real prices in integer seconds or another fixed unit from a dry run on the standard. Replace every example cost, cap and error. Use `reason` to reference local approval for each permitted entry. A resistance plus ideal inductance is only a starting hypothesis. If it is not justified, register a larger family before acquisition. A post-outcome model change is exploratory.
7. Take only the requested, signed-off paid point. A probe costs its registered price even if the reading leaves the decision unresolved. A declined, failed or missing request remains in the denominator. After the second forecast is frozen, the custodian acquires 8 kHz and 80 kHz for scoring. Recheck the pilot and standards for drift before revealing the target. Log time spent, additional readings and any deviations. Report actual point counts separately from repeated samples and measurement costs.

## Files and commands

Copy the [disabled template](../examples/coupon-template) to a private study directory in a separate writable project checkout. Complete the design and condition strings consistently. The pilot CSV contains exactly `frequency_hz,re_mohm,im_mohm` with one row per pilot tone. Set the two `sha256` references in `capture.json` to the raw file digest. Use `systematic_mohm` as a conservative common radius, the maximum across pilot components. Enter the operator's permission and calibration references in `approval`, set `quality_checked` only after the checks, and keep all files private. The pilot in this protocol uses real and imaginary impedance. For an S1P file see the [import note](import.md).

The example below assumes an installed CLI and a working directory containing the project. `D` points to the private trial directory. No command talks to hardware.

```sh
fork capture "$D/design.json" "$D/pilot.csv" --spec "$D/capture.json" --out "$D/evidence.json"
fork verify "$D/design.json" --claim "$D/claim.json" --evidence "$D/evidence.json" \
  --budget "$D/budget.json" --out "$D/before-receipt.json"
fork request "$D/before-receipt.json" --out "$D/request.json"
python -m integrations.trial freeze "$D/before-receipt.json" --out "$D/before.json"
```

Record the returned digest as START before executing the experiment. Stop with an abstention if there is no certified purchase or no finite two-sided predictive interval. The operator creates `observation.json` following [the observation schema](evidence.md). Include `acceptance` with `local_permission`, `raw_sha256` of the paid acquisition, `calibration` and `quality_checked`. Keep the local approval and raw file for checking. Demand exactly the channels in the request. Save previous records unchanged.

```sh
fork update "$D/before-receipt.json" "$D/observation.json" --out "$D/after-receipt.json"
python -m integrations.trial after "$D/before-receipt.json" --before "$D/before.json" \
  --start "$START" --observation "$D/observation.json" --child "$D/after-receipt.json" \
  --out "$D/after.json"
```

Record the second digest as FINISH. Only the custodian releases `target.json`. It has `format` equal to `fork.reveal/1`, `source` equal to `permissioned`, `condition`, `before` and `after` equal to the two digests, `reference`, and `values` and `errors` for `a.re` and `b.re` in mΩ. Include a fresh `acceptance` record for the target acquisition. Use the actual input names if the design was renamed.

```sh
python -m integrations.trial score "$D/before-receipt.json" --before "$D/before.json" \
  --start "$START" --observation "$D/observation.json" --child "$D/after-receipt.json" \
  --after "$D/after.json" --finish "$FINISH" --target "$D/target.json" --out "$D/score.json"
```

The [complete retrospective handoff](../results/handoff) uses published development data and a different frequency menu. `python -m tools.archive_handoff` rechecks it. Its improvement interval includes zero. It is not a successful acquisition by an outside group.

## Adoption and analysis

A first adoption needs an independent institution's record showing that it chose a real action because of the proposal, acquired it with permission, froze a revised forecast before the hidden acquisition and reduced the error on a separately recorded target. Prefer the robust endpoint and include the raw and uncertainty-adjusted effect. A single event is not general validation. A follow-up study should randomize the selector across independent rigs or use a separately funded complete sweep for retrospective comparisons, stratify by mechanism, pre-register a sample-size calculation with a meaningful error difference, and disclose abstentions and every invalid run. Never relabel emulator or archive runs as new trials.

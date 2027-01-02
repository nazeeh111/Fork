# Can a reading on one device qualify another?

[Eight-page research note](../paper/Transfer.pdf) · [Single-device audit](order_margin/README.md) · [Proof and comparison](order_prices/README.md) · [Source terms](order_margin/NOTICE.md)

Two simulated devices run the same ten 25 mA holds. On the next hold one drops 16.951 mV and the other drops 17.016 mV. The ceiling is 17 mV. Both explanations fit the earlier measurements and a proposed set of 35 further reports across 29 workloads. One extra acquisition separates them.

![A proposed test yields 0 to 6 microvolts in one model and 26 to 32 in the other.](../assets/replica.svg)

From the repository root, build one offline executable with Python 3.11 or later. Use a new path for each build. The standard portable commands remain available. The extensions are included in this build and the source checkout.

```sh
python3 -B -S -m extensions.build --out work/fork-evidence.pyz
app=work/fork-evidence.pyz
python3 -I -B -S "$app" pair --out work/replicas.json
python3 -I -B -S "$app" pair --check work/replicas.json
python3 -I -B -S "$app" transfer --slack-mohm 50 --spread-mohm 2 --budget 35
```

The portfolio price is **36 contrasts**. Each contrast requires three separately reset trajectories. A budget of 35 supports a cross-device spread up to about **1.343 mΩ**. This limit is conditional. An engineer must justify the actual spread for the application.

## Two inputs that must come from the engineer

- **Within one device** use `--slack-mohm` to bound the additional history-dependent resistance beyond a component that preserves stress order. The perturbation is repeatable, nonnegative and zero inside the calibrated band. The underlying ordered component can be a different unknown nonlinear function on each device.
- **Between devices** use `--spread-mohm` to bound how far any two total additional resistances can differ after identical histories. Use `unlimited` to remove transfer. An asserted bound of zero says the responses agree exactly. Keep unrelated devices in different invocations.

The system returns the cheapest plan that can keep serving **all compatible ordered references** while requiring every passing decision to cover the larger perturbed family. A perturbed device can fail. The verifier can also conclude that the data or instrument menu are inadequate. The [proof](../paper/Transfer.md) states the information available to the planner.

## Replay the observation that changes the decision

Isolate two jobs from network C. The simulation below uses a 50 mΩ residual allowance and permits a 2 mΩ difference between the two devices. The independent full-portfolio calculation above covers six networks. These next numbers refer to the two jobs only.

```sh
python3 -I -B -S "$app" jobs work/panel
quote_fork_replicas() {
  python3 -I -B -S "$app" panel \
    --job C-3-2 work/panel/C-3-2 work/panel/C-3-2/verified 1 \
    --job C-4-2 work/panel/C-4-2 work/panel/C-4-2/verified 1 \
    --basis "Network C simulated replicas" --slack-mohm 50 --budget 7 "$@"
}
quote_fork_replicas --capacity --out work/capacity.json
quote_fork_replicas --spread-mohm 2 --out work/quote.json --template work/blank.json
```

Each `--job` gives a distinct label, an input folder, a verified step folder and a positive integer price per contrast. The capacity report answers a planning question. It cannot attest to a device property. With seven credits the quoted spread may be as high as about 8.843 mΩ. The plan at 2 mΩ has five measurements whose results can cover both jobs and two separate reads for slot 11.

![The first five measurements cover both replicas. Each needs a separate slot 11 reading.](../assets/sharedpanel.svg)

The following six reports are consistent with opposite outcomes. Save the assessment and both executable models, then verify them against the original jobs.

```sh
quote_fork_replicas --spread-mohm 2 --using work/quote.json \
  --returns work/panel/simulated/six.json --out work/after-six.json --models work/worlds.json
quote_fork_replicas --spread-mohm 2 --using work/quote.json \
  --returns work/panel/simulated/six.json --check work/after-six.json --check-models work/worlds.json
```

Only slot 11 of C-4-2 is still exposed. Check a passing return, a borderline return and a forced failure separately. The 25 µV row is a sensitivity check under the broader model. It fits neither example device from the introduction.

```sh
quote_fork_replicas --spread-mohm 2 --using work/quote.json \
  --returns work/panel/simulated/low.json --out work/low-result.json --gate
quote_fork_replicas --spread-mohm 2 --using work/quote.json \
  --returns work/panel/simulated/borderline.json --out work/borderline-result.json
quote_fork_replicas --spread-mohm 2 --using work/quote.json \
  --returns work/panel/simulated/high.json --out work/high-result.json
```

| Seventh simulated contrast | Decision | Peak range on C-4-2 at the cold contact |
|---|---|---:|
| Pending | `incomplete` | 16.9439294 to 17.0164295 mV |
| 6 µV | `covered` | 16.9514294 to 16.9664295 mV |
| 25 µV | `still_exposed` | 16.9989294 to 17.0139295 mV |
| 26 µV | `contact_failure` | 17.0014294 to 17.0164295 mV |

The lower end is rounded down and the upper end is rounded up. These intervals refer to the specified cold response. A 25 µV contrast still allows a passing model. At 26 µV, even subtracting the complete 3 µV error gives 2.3 mΩ at the 10 mA read. That forces a mean of at least 17.001429 mV at the specified cold response. Further consistent measurements cannot restore that headroom. The actual cold circuit could have more headroom. Responses depend on earlier currents only. Each job represents a fixed device or condition. Never give a simulator an identity chosen by a future load suffix. The models exported after six reports are reconstructed from the enlarged family. They can differ from the constructed pair that generated the example.

## Use a different workload

1. Complete a [cold qualification](../docs/trace.md) and a verified [ordered history check](../docs/carryover.md). For the folder layout see [the source handoff](../tools/history_case.py) or inspect the exported jobs. The step needs `decision.json`, `verified.csv` and any `returns.json`. Every call checks these against the original inputs.
2. Specify the clock, reset state, calibrated band, possible retentions, error bounds, access restrictions and costs using your own documents. Each label denotes a separate experimental allocation. Do not duplicate a grant under another label. The software cannot authenticate an operator or detect every misuse of identical evidence. `--basis` records why transfer is defensible. It cannot make that physical assumption true.
3. Use `--capacity` for sensitivity analysis. Use an independently supported `--spread-mohm` for the actual quote. Keep every plan and return in a private study directory. Pin the exact jobs and externally supplied measurements separately from the report.
4. Get separate authorization before any real attempt. A previous grant for calibration or the old history decision cannot authorize a new test. No command controls a device. The proposed action must fit independently established safe limits. Use only known held currents with the same reset and clock.
5. To submit a cumulative return, copy the blank sheet and supply the completed prefix of rows in order. Keep the original plan digest, source, job and one-based slot. Give each row a reference and a signed decimal `contrast_mv` in **millivolts**. For example, 6 µV is `"0.006"`. For an aborted attempt replace `contrast_mv` with `abort` and a reason. End the record at that attempt. All reported attempts cost their listed price.
6. For permissioned jobs every new attempt requires the `approval` object with `local_permission`, `calibration`, `quality_checked: true` and a distinct `raw_sha256` referencing the local record. Pin originals and validate the grant externally. The checker inspects fields and binding. It has no access to the private acquisition or external approvals. The check rejects a digest that appears in any supplied original job or in another new attempt. Different digests alone cannot prove two files came from different acquisitions. Never publish captures.

### Keep the preceding decision

For each new attempt, keep the previous decision digest under separate custody. With `--using` and `--returns`, add `--previous-sha256 HEX`. On the first attempt use the digest of the original quote. Later use the digest of the immediately preceding assessment, while `--using` still points to the original quote. The digest is SHA-256 of Fork's canonical JSON including the final newline. Keep the returned decision and advance the saved digest even on a valid gate refusal. Only `incomplete` permits another observation.

A pinned update rechecks all preceding prefixes, requires exactly one new attempt and rejects changed history or observations after a terminal decision. Permissioned command-line updates require this pin. Repeated permissioned task identities are refused so aliases cannot create more quota. The Python API supports `returns.update(..., previous_sha256=pin, **query)`. Omitting the pin there or in a synthetic CLI replay gives a retrospective batch assessment. It cannot enforce continuity between submissions. A custodian must retain the latest digest independently and prevent rollback or two purchases from the same parent.

If measured sites share a drifting additive correction, consider the [calibration workflow](bridge/README.md) instead. Its graph and observations define a different physical contract.

### What the meter has to measure

The contrast is the final-slot mean of the combined prefix and read, minus the corresponding means of the prefix-only and read-only runs. Each starts from the same resting state. The reported error must cover **the complete difference**, including timing, drift, integration and offsets. See [the acquisition contract](../docs/carryover.md#bring-another-job). A failed reset or unbudgeted drift invalidates the interpretation.

A proposed action includes the highest report compatible with the ordered class and a sufficient upper threshold for its assigned targets. Always run the full return checker. A low report can still contradict earlier evidence. Intermediate samples in a full waveform convey more information than the final contrast. The minimum-price claim applies only to the listed observations.

### Gate behavior

The command emits JSON. Without `--gate`, exit 0 includes a valid counterexample or refusal. With `--gate`, only `retained` before any extra purchase or `covered` after returns gives exit 0. Valid unresolved, unavailable or negative outcomes give 1. Invalid inputs give 2. `--capacity` is deliberately ineligible for gating.

| Result | Meaning |
|---|---|
| `needs_evidence` | The quote fits the budget. Its proposed readings are hypothetical. |
| `no_shared_reference` | The old reports rule out every ordered reference at the claimed spread. Check the identified pair of bounds. |
| `insufficient_menu` or `insufficient_quota` | An uncovered target or a count constraint blocks the guarantee. |
| `over_budget` | A sufficient plan costs more than the available credits. |
| `unresolved` | Search stopped at a resource limit. No minimum is claimed. |
| `incomplete` | Some planned readings are pending and a slot remains exposed. |
| `inconsistent` | The complete response class no longer fits the reports. Investigate calibration and model assumptions. |
| `aborted` | The attempt was counted and the session stopped. |
| `still_exposed` | All planned reports are present and the frozen contacts allow both a pass and a failure. |
| `contact_failure` | At least one frozen cap is impossible under all remaining explanations. Stop even if tests remain. This does not establish failure for every cold circuit. |

`--models` exports an adverse model for compatible open cases and a meeting model when one exists at the frozen contacts. A missing meeting model includes a conflicting interval. The application cannot infer a failure on all possible cold circuits from a failure at these contacts. Even a quote with no surviving ordered reference can expose two diagnostic responses in the larger family. This never restores the service-price claim. Model export is limited to 192 distinct histories and 2,048 combinations of histories and jobs. The pricing path is separate.

### Python from the checkout

Run this after the command example. Check every input again at your automation boundary. Keep private job and credential data out of version control.

```python
from pathlib import Path
from extensions.order_margin.audit import load_case
from extensions.order_prices import panel, returns, opponent
from fork.io import read, encode, require

root = Path("work/panel")
jobs = {name: load_case(root / name, root / name / "verified") for name in ("C-3-2", "C-4-2")}
query = dict(
    costs=dict.fromkeys(jobs, 1),
    basis="Network C simulated replicas",
    slack_mohm=50,
    spread_mohm=2,
    budget=7,
)
plan = read("work/quote.json")
require(encode(panel.assess(jobs, **query)) == encode(plan), "Changed quote")
paid = read(root / "simulated/six.json")
decision = returns.update(jobs, plan, paid, **query)
models = opponent.export(jobs, plan, paid, **query)
require(encode(models) == encode(read("work/worlds.json")), "Changed models")
print(decision["status"])
for arm in ("meeting", "adverse"):
    print(arm, float(max(opponent.predict(models, "C-4-2", arm))))
```

Changing a model’s input predicts an extrapolation. It never qualifies a different command. [Reproduction steps and data rights](order_prices/README.md) · [Verification limits](../docs/acceptance.md)

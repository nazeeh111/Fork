# Decide a loss limit from a partial response

Use this interface when a quantity starts at zero, never falls and rises at a nonincreasing rate. For a voltage floor, subtract each loaded voltage from the same reference. The loss ceiling is that reference minus the floor. Record units, time base, loading condition, error boxes and any known violations of those assumptions. Include reference uncertainty in the loss errors. A shared reference can induce dependence. The independent boxes here are a conservative relaxation and their information price may then be too high.

## Follow a decision

All commands run from the source checkout with Python 3.11 or later. They need no downloaded measurements.

```sh
x=examples/shape
python3 -B -m fork shape "$x/spec.json" --out work/decision.json
python3 -B -m fork shape-check "$x/spec.json" work/decision.json
python3 -B -m fork shape-update-check "$x/spec.json" "$x/certificate.json" \
  "$x/sample.json" "$x/update.json"
```

The pilot is a 50 mV drop at index 1 with ±5 mV residual. At index 10 the reported drop can be anywhere from 40 to 555 mV. Both extremes have admissible piecewise linear witnesses. The threshold of 200 mV remains open. For a 40 mV guard, any action strictly after index 136/19 separates the two outer classes. Index 8 is the cheapest permitted one, costing seven credits. The example reading there is 90 mV. The new recorded interval is 80 to 800/7 mV, which proves the original limit within the contract.

The [price proof](../research/shape.md) includes a pair of opposite outcomes with a shared transcript up through the cheaper times. The smallest sufficient historical evidence is recorded separately from the actual expense. In this example just the second measurement and the trusted origin suffice for the updated proof.

## Edit the question

Start from [spec.json](../examples/shape/spec.json). For exact nonintegral quantities use a decimal or rational string. The series can contain up to 256 readings and 256 future actions. Keep the origin implicit. Supply strictly increasing positive times, with the horizon strictly later. Units can be named freely. Costs and budgets are integers. An observation's `error` is its absolute half-width. An action's `permitted` field is an explicit constraint, with a local reason. The analog future error must be at least the last historical error. Use a channel menu to describe improved precision.

The recorded interval includes `target_error` even if the latent response is known exactly. Set it to zero for a claim about the latent value. The guard must be larger than the target error. The paid update consumes a permitted affordable action, deducts the cost and removes elapsed actions. It may differ from the proposed action. Bind its `parent` to the canonical hash of the actual prior certificate. Keep the original observation, specification and certificate.

```python
from fork import shape_bounds, check_shape
from fork.io import read, sha
from fork.observation import advance, verify_update

s = read("examples/shape/spec.json")
receipt = shape_bounds(s)
r = check_shape(s, receipt)
assert r["status"] == "ambiguous"
sample = read("examples/shape/sample.json")
assert sample["parent"] == sha(receipt)
child = advance(s, receipt, sample)
assert verify_update(s, receipt, sample, child)["status"] == "verified"
```

`shape-check --gate` succeeds only on the unguarded threshold verdict `verified`. An empty request is never evidence of a pass. Examine `status` and `plan.status` individually.

| Decision or plan | Meaning |
|---|---|
| verified / falsified | The entire recorded interval is within / above the limit. |
| ambiguous | Both outcomes are attainable. Inspect the two paths. |
| inconsistent | A short subset contradicts the contract. The minimum required widening is diagnostic. Quarantine the claim. |
| no_test | At least one outer class is already impossible. The unguarded threshold may remain open. |
| request / over_budget | A sharp price exists. Only an affordable plan issues a request. |
| indistinguishable | Opposite outcomes can agree on every permitted measurement. |

## Value of a reading

```sh
python3 -B -m fork shape-advice "$x/spec.json" "$x/prior.json"
```

The optional one-step estimate uses a supplied bank of historical profiles, each ending **before** the unobserved target. Give a single first-index pilot in integer microvolts, common error and an index horizon at most 256. The nearest 12 references and initial losses forecast how often a purchase would produce a decision, net of a cost penalty. In this artificial bank, at index 9 eleven of twelve rescaled profiles predict a decisive reading for eight credits. The guaranteed margin choice is index 8. The prior influences the acquisition only. No imputed reading enters the proof. The forecast yield is an empirical score, without a coverage guarantee.

## Several sensors and shared failure modes

```sh
python3 -B -m fork instruments "$x/spec.json" "$x/menu.json"
python3 -B -m fork instruments-check "$x/spec.json" "$x/menu.json" "$x/instruments.json"
python3 -B -m fork instruments-read "$x/spec.json" "$x/menu.json" \
  "$x/instruments.json" "$x/reports.json"
```

A channel inherits permission and charge from its nominal action. Add any channel-specific cost. Use `early` and `late` for the possible timing offsets and `radius` for the error before encoding. A positive `quantum` specifies signed, unclipped nearest-integer codes, with half steps rounded upward. A zero quantum returns the physical value. Check saturation and time uncertainty outside Fork. Group channels that can fail together. Assume a faulty group may replace any report, and an erasure group may drop individual replies.

In the [fixture](../examples/shape/menu.json), one arbitrary faulty group and one additional erasure require four distinct informative groups. Index 6 is reserved. The main channel's copy shares a converter. The coarse and jittered alternatives cannot separate the two classes. The optimal set costs 32 credits. Submit all four named keys and use JSON `null` for a missing report. The test replies exclude clear failure even with the two fault allowances. They cannot authorize the 200 mV limit. An intermediate endpoint can explain a report that excludes both margins.

## Streaming integration

Use [fork_shape.h](../integrations/fork_shape.h) for the unguarded bound in a C99 host. No allocator or floating point is required.

```c
#include "integrations/fork_shape.h"

int main(void) {
    fork_shape state;
    if (fork_shape_init(&state, 10, 200000, 5000) != FORK_SHAPE_EMPTY) return 1;
    if (fork_shape_push(&state, 1, 50000, 5000) != FORK_SHAPE_AMBIGUOUS) return 2;
    if (fork_shape_push(&state, 8, 90000, 5000) != FORK_SHAPE_VERIFIED) return 3;
    return 0;
}
```

Only use `state.out` after `VERIFIED`, `FALSIFIED` or `AMBIGUOUS`. The upper value is a fraction. Keep both numerator and denominator. Never truncate it down for release. Treat `INVALID`, `CONFLICT` and `FULL` as terminal. Rebuild a fresh state from authorized history after investigation. All times, radii and magnitudes must fit in 10,000,000 input units. Default storage holds 64 hull contacts. A long concave trace may need more. Define `FORK_SHAPE_CAPACITY` consistently in all translation units.

With the optional studies restored, run `python3 -B -m tools.shape_native --sanitize` on a compiler supporting the undefined-behavior sanitizer. The [native record](../results/arts/native.json) covers overlapping archive prefixes, irregular times, exhaustive short words, range boundaries and ring-buffer wraparound. This is host testing. A firmware deployment needs independent clock, arithmetic, memory, failure and integration checks.

## Permissions and limits

Use `source: synthetic` only for designed examples and `archive` only for licensed historical records. For a new permissioned trace, set `source` to `permissioned`. Both the specification and each acquisition need an `approval` object with `local_permission`, `calibration`, `quality_checked` set to true and `raw_sha256` of the locally retained record. The adapter checks syntax. A person or authorized system must verify the permission, instrument, calibration and custody. Keep live records and receipts outside publications.

[Samsung transfer](../results/arts/README.md) · [Sodium-ion transfer](../results/sodium/README.md) · [A different model for relaxation spectra](monitor.md) · [Evidence format](evidence.md)

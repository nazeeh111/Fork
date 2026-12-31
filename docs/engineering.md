# Connect an engineering workflow

## Start with a time-domain job

For multiple instruments or uncertainty in current readback, see the [meter workflow](meters.md#use-python-or-an-engineering-agent). `fork.reduce_capture(metadata, raw_bytes)` checks a local scope export. Keep the original bytes and operator approval with their custodian. The [timestamp contract](waveforms.md) gives units, calibration, unsupported signals and the CLI replay.

A complete self-contained handoff needs only `spec.json`, `requirements.json`, the held-current proposal and the aligned calibration in [the job folder](../examples/accelerator). See [the file contract](trace.md) for required fields. A design agent can use this example from the source checkout.

```python
from fork import qualify, check_qualification
from fork.io import read
from fork.trace_files import read_job

job = read_job("examples/accelerator")
constraints = read("examples/accelerator/requirements.json")
first = qualify(job, constraints)
assert check_qualification(job, constraints, first)["status"] == "request"
reading = read("examples/accelerator/linear.json")
after = qualify(job, constraints, report=reading, previous=first)
checked = check_qualification(job, constraints, after, report=reading)
assert checked["status"] == "verified"
print(checked["verified_profile_ma"])
```

To avoid granting file access to an agent, send one JSON object per line to `fork agent`. Use `op` equal to `qualify` and `args` containing the expanded objects `spec` and `ask`. For the next stage include the prior decision as `previous` and the independently returned `report`. The operation `qualify-check` expects `spec`, `ask` and `document`, plus `report` if one is bound. An `ok` transport flag only means the operation completed. Require the result's own status and confirm that the schedule, units and execution deadline match the job. The local line protocol performs no instrument access.

For a narrower check use `verify_trace` and `check_trace` or `retime_load` and `check_retime` from Python. The JSON operations also include `trace`, `trace-check`, `trace-update`, `trace-update-check`, `retime`, `retime-check`, `calibrate`, `calibrate-check`, `calibrate-attack` and `calibrate-read`. [Transient theory](../research/trace.md) · [Work interface](work.md) · [Step history](shape.md)

## 1. Submit a claim

Install the wheel or run the project as a Python module. A complete example for a machine-generated design uses the specified load spectrum, its operating condition, a written list of assumptions, a measured or synthetic pilot, a tested frequency menu and an upper limit. The input grammar decomposes a design statement into named channels, a quantifier, units and a tolerance. An agent should ask the designer to resolve missing units or incompatible operating conditions before submitting a claim.

```python
from pathlib import Path
from fork import verify, check
from fork.io import read, write
from fork.operations import request, update, check_step

p = Path("examples/rail")
inputs = {k: read(p / (k + ".json")) for k in ("design", "claim", "evidence", "budget")}
before = verify(**inputs)
decision = check(before, **inputs)
write("work/first.json", before)
if decision["plan"]["status"] == "request":
    write("work/proposal.json", request(before))
```

A caller reading JSON lines can run `fork agent` on standard input and output. Send one object per line with `op` and `args`. Every response has `ok` and either `result` or `error`. Use new lines for records, escape embedded newlines in sweep data, keep decimals as strings, and route every successful result through independent checking. [The executable client](../integrations/agent.py) validates this transport. It never authorizes a device.

| Operation | Named arguments |
|---|---|
| `verify` | `design, claim, evidence, budget` plus optional `support` and `random_state` |
| `check` | `receipt` and optional corresponding input pins |
| `capture` | `design, spec, sweep` where sweep is UTF-8 text |
| `request` | `receipt`, optional `passive` boolean |
| `update` | `receipt, observation`, optional `passive` |
| `step-check` | `parent, observation, child`, optional `passive` |
| `revise` | `receipt` |
| `identify` / `identify-check` | `receipt` / `receipt, document` |
| `boundary` / `boundary-check` | `receipt`, optional `materialize` / `receipt, artifact` |
| `margin` / `margin-check` | four inputs and optional `kind` / `document` with optional pins |
| `stress` / `stress-check` | `receipt`, optional `kind, materialize, sparse` / `receipt, artifact` |
| `expand` / `expand-check` | `receipt, radius` / `receipt, radius, child` |
| `harden` / `harden-check` | `receipt, radius` / `receipt, artifact` with optional `radius` |
| `shunt` / `shunt-check` | `receipt, catalog` / `receipt, catalog, doc` |
| `frontier` / `frontier-check` | `receipt`, optional `radius` / `receipt, artifact` with optional `radius` |
| `compile-price` | `receipt, radius`. Emit a standard physical and experiment certificate for a contact. |
| `hidden` / `hidden-check` | `receipt, tone, limit` with optional `margin` / `receipt, artifact` |

The `kind` of a margin or series stress is `fit`, `pass` or `breach`. A fit asks whether any response exists. Pass asks for a compatible passing response. Breach requires a strictly failing example. An infimum can be zero without a strict violation at zero. Read the status and bracket together.

The [voltage interface](monitor.md) lists the pulse, time-bound, C compiler and integer score operations. These also run through the local JSON-lines protocol.

## 2. Check before spending

- For an EDA pipeline, use `--gate` for the submitted class and `--passive-gate` when a power loss claim must survive removing the source caps. `fork circuits` exports only generated linear passive circuits for replay. No user netlist is executed.
- For a robotics drive, supply the predicted RMS spectrum at one named operating point. Derating changes task performance. Confirm mechanical capability after any revision. A point passing the electrical loss claim does not qualify a robot.
- For an autonomous laboratory, put a separate custodian in front of the instruments. It owns the safe operating procedure, permission, calibration, liability and raw data. Fork returns a proposal with an action ID, quantities, cost and uncertainty. The custodian may decline it. A `permitted` flag inside the optimization menu is a planning constraint and never an instrument authorization.
- For another simulator, consume `result.witnesses` or the generated `.cir` files. Check complex sign, units and whether the known series resistance has been included. A one-port deck exports the unknown port only. A composed shunt deck includes the known series path.

## 3. Exercise one offline intervention

```sh
p=results/loops/ring
python -m fork request results/rail/receipt.json
python -m fork execute results/rail/receipt.json --fixture "$p/fixture.json" \
  --approval "$p/1/approval.json" --out work/observation.json
python -m fork update results/rail/receipt.json work/observation.json --out work/child.json
python -m fork step-check results/rail/receipt.json work/observation.json work/child.json
```

The example uses ngspice. For a table-only replay use `results/cell/receipt.json` and `results/loops/archive`. `--passive` selects the request from the broader passive model. Use that flag consistently through request, execution, update and checking. The command accepts only an exact offline approval binding the fixture, request, action and cost. That digest detects accidental mismatch. The offline adapter checks saved and new table values directly and uses a separate nodal calculation to check simulated responses before reuse. It does not authenticate a human approver. The agent protocol intentionally has no execution operation.

## 4. Add a new apparatus

The [thermal example](../integrations/thermal.py) is ordinary Python producing four JSON objects. It imports no solver code. For ten-second sampling at a fixed heating step, x is the fraction of a relaxation mode retained per interval. Its rise at step j is 8(1 - x^j) times thermal resistance. The [generated case](../examples/thermal) allows entire distributions of fast package and slow enclosure responses. A generic future prediction can be a linear combination of the generated channels and a known baseline.

For a different apparatus, justify positive block weights, rational kernels, units and caps from its physics. Split a signed quantity into positive blocks only if their independent variation is physically permitted. For kernels needing approximation, include a proven remainder in every affected observation and claim or use an external checker. Feeding a simulator grid into a rational block confers no continuous guarantee without that modeling argument. Keep a simple exact test, an out-of-class test and a contradictory record. Replicate the held-out target with a source independent of the verifier.

## Reconsider a schedule when memory matters

Use [history verification](carryover.md) with an existing cold release. `carryover` and `carryover-check` accept `spec`, `ask`, `base` and `probes`. `revisit` and `revisit-check` use `fixture` in place of `probes` and can also receive `prior`. The optional cold `menu` and `report` stay separate from paid contrast `returns`. To continue a test supply the immediately preceding `previous`. A check needs the current `document`. All four operations require the actual inputs. File-backed waveform reductions stay outside the data-only agent boundary.

The `history-models` operation takes `spec`, `ask`, `base`, `setup` and `decision`. Here `setup` is the relevant probes or fixture object. Supply the same optional evidence. It emits a model pair after independent replay. A model can be evaluated through `fork.predict.simulate`. Predictions from these examples do not constitute new observations.

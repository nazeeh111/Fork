# When one calibration can replace a retest

A test engineer has 25 readings near a resistance limit. The meter has an unknown offset and may drift between readings. Should the lab recover a stored reference, retest individual parts, or withhold the whole lot?

Fork computes the **least total cost that guarantees a decision for a specified class of good parts**. It checks any actual pass against all compatible parts, including ones outside that class. It can show two complete explanations for why a cheaper plan fails.

[Derivation and limits](../../paper/Calibration.md) · [Lean theorem](Bridge.lean) · [Broken links](Cuts.lean) · [Price checker](check.py) · [Archive provenance](../../data/bit/README.md)

## Run a complete example

From the repository root use Python 3.11 or later. This example is synthetic. It runs offline with the standard library.

```sh
python3 -B -S -m extensions.bridge --demo work/cal
check_fork_meter() {
  python3 -B -S -m extensions.bridge --csv work/cal/sites.csv \
    --meter work/cal/meter.json "$@"
}
check_fork_meter --check work/cal/quote.json
check_fork_meter --challenge site.J13 --out work/cal/device.json
check_fork_meter --jumps 1 --challenge zero.J13 --out work/cal/break.json
check_fork_meter --jumps 2 --out work/cal/two.json
check_fork_meter --window --out work/cal/window.json
```

With the [portable build](../README.md), replace `python3 -B -S -m extensions.bridge` with `python3 -I -B -S work/fork-evidence.pyz bridge`.

Every site reads 4.93 mΩ. Every limit is 5 mΩ. The intact reference devices have at least 0.20 mΩ of headroom. The engineer accepts a ±0.50 mΩ correction and a maximum change of 0.012 mΩ per epoch. Only one stored standard reading is available, at the midpoint. The posted cost of reading it equals one retest.

| Possible abrupt jumps in the correction | Minimum cost | One optimal batch |
|---:|---:|---|
| 0 | 1 | Recover the standard at J13 |
| 1 | 3 | Retest J01, J13 and J25 |
| 2 or more | 25 | Obtain local evidence at every site |

These are **three different physical contracts**. Only the first fits the example budget. A borrowing assumption can dominate any algorithmic advantage. The exact drift limit for one credit with no jumps is **1/80 mΩ per step**. The window calculation is a sensitivity analysis. It cannot justify that tolerance on an instrument.

Look in `break.json`. The `reference_max` vector and `challenge.alternative` fit the original readings and the same proposed midpoint report. The alternative allows a jump before J02. J01 then exceeds its limit. `device.json` demonstrates that even with no jumps, the similarly priced midpoint device test can miss violations at the two ends.

### Submit a simulated observation

The quote digest identifies the exact plan and the inputs that led to it. The example below gets the digest from the freshly generated synthetic quote. For an actual study retrieve the independently held digest instead.

```sh
pin=$(python3 -I -B -S -c 'import hashlib, pathlib; print(hashlib.sha256(pathlib.Path("work/cal/quote.json").read_bytes()).hexdigest())')
check_fork_meter --using work/cal/quote.json --previous-sha256 "$pin" \
  --returns work/cal/low.json --gate --out work/cal/pass.json
check_fork_meter --using work/cal/quote.json --previous-sha256 "$pin" \
  --returns work/cal/low.json --gate --check work/cal/pass.json
```

The low return is a correction of −0.12 mΩ. It covers all 25 sites. The other two files are separate hypothetical worlds, each starting from the original plan. `border.json` leaves both outcomes possible. `high.json` forces a violation. `--gate` exits 0 only for `covered`, 1 for a valid result that withholds release, and 2 for invalid input. Without the flag a valid refusal also exits 0. The demo and drift window cannot be used as gates.

## Use your measurements

Start with the generated files. Save each study in a new private folder. Never add raw inputs, calibration records or identifying details to Git. CSV columns are positional and the header must be exact.

```csv
site,reported,error,limit,guard,retest_cost,standard_cost
L,4.93,0.01,5,0.20,1,
M,4.92,0.01,5,0.20,2,1
R,4.94,0.01,5,0.20,1,
```

* One row is one stable site and one epoch. Order the rows by acquisition. Give each a unique identifier starting with a letter. Use one physical unit throughout. Errors are simultaneous absolute bounds on the indicated observation.
* The true value equals the reported reading **plus** a signed correction, within `error`. `offset` bounds the magnitude of each correction. `step` bounds a change per row transition. For variable spacing, use a justified conservative maximum or the general graph. `range` contains every possible true site value.
* `limit` is the largest acceptable value. `guard` is the additional margin for the devices that a plan must always serve on an intact chain. The reference must be nonempty. A guarded limit is never inserted as evidence for a release.
* A positive integer `retest_cost` offers an independently corrected measurement of this same site, with error `retest_error`. A `standard_cost` offers a measurement of the signed correction for this **specific epoch**, with error `standard_error`. A blank cost forbids the action. A present-day recalibration is not evidence for an earlier epoch without an independently supported link. An ordinary repeat through the same unknown bias is not an independent retest.
* `--jumps K` removes the drift constraint at up to K unknown transitions. The absolute correction bounds still apply. The guarantee serves intact guarded devices and protects against the larger population. Check `minimum_jumps` and `minimum_passing_jumps` after each observation. A null value means that even dropping all adjacency links cannot make the corresponding class feasible. The marginal bounds can come from different jump locations.
* Use `--window` to find the first drift consistent with the guarded observations and the last affordable drift, endpoints included. `unlimited` means the budget still suffices after drift constraints become redundant. `no_reference` or `no_affordable_step` is a refusal. `unresolved` reports a computation limit.

### Preserve the history

Supply a cumulative document of this shape. The first return uses the original quote digest for both `parent` and `--previous-sha256`. Later returns keep `parent` fixed and use the last decision digest with `--previous-sha256`. Append exactly one row in the order in `batch`. The batch is a worst-case price. `next` is the current proposal.

```json
{"format":"fork.bridge-returns/1","parent":"<quote digest>","readings":[
  {"id":"zero.J13","value":"-0.12","reference":"Simulated correction"}
]}
```

Set `source` to `permissioned` in the meter contract for any real input. Include a meaningful `basis` and `approval` in the initial contract and a separate `approval` in each reading, including a stopped attempt. Each approval has `local_permission`, `calibration`, `quality_checked: true` and a distinct `raw_sha256` naming the local acquisition. Keep the original raw bundle and calibration independently. A signed-off, externally validated acquisition is required. These fields bind a record. They cannot prove custody or grant access.

Replace `value` by `abort` and a reason to charge an attempted but unusable acquisition. Stop on every outcome except `incomplete`. Preserve the next digest after any successful evaluation, including a valid gate refusal. Do not accept a new branch from an old digest. The checker is stateless. A custodian outside Fork must retain the latest tip, serialize purchases and validate timing, operator permissions and device safety. No command talks to a meter.

### General bounded graphs

Pass `--study work/cal/study.json` for the equivalent no-jump graph. Each node has a finite [lower, upper] interval. A link bounds `left − right`. The target and reference dictionaries give upper bounds on named nodes. An action measures one named node with its own absolute error, positive integer cost and `permitted` flag. For an unfamiliar application, the node intervals and links must jointly contain every physically possible response. A counterexample only proves physical realizability when the converse is justified as well.

```python
from fork.io import read
from extensions.bridge.engine import solve
from extensions.bridge.check import check

study = read("work/cal/study.json")
price = solve(study, challenge=["site.J13"])
assert check(study, price, challenge=["site.J13"]) == "needs_evidence"
assert price["challenge"]["violates"] == ["site.J01", "site.J25"]
```

The general price checker accepts any proved optimum, including a tie. It does not certify the provenance of an arbitrary policy. The CLI's `--check` rebuilds and compares the canonical result, as does the update path. When buying a measurement use the original unchallenged plan. For CSV jumps and window reports the CLI replays their construction. The independent graph price checker covers ordinary graph prices and full-menu impossibility only. For other outcomes inspect the reported conflict or reason. The study format and input grammar are shared with the checker.

The general solver supports 2,048 nodes, 32,768 interval links and 1,024 actions. Pricing can grow exponentially. The search declines a minimum after 100,000 residual sets or recursion exhaustion. Windows support 192 sites, reduced to 128 for jump analysis. Jump studies support 128 sites. Fractions and signed decimal strings are accepted within the parser's size limits. Use ordinary physical units. Exact arithmetic does not eliminate sensor error.

## Reproduce the checks

Run `python3 -B -S -m unittest discover -s extensions -t .` and the commands below. The archive comparison requires the [restored BIT-EIS CSVs](../../docs/reproduce.md). The optimizer comparison requires SciPy. The main demo requires neither.

```sh
python3 -B -S -m extensions.bridge.games
python3 -B -S -m extensions.bridge.test_jumps
python3 -B -S -m extensions.bridge.archive
python3 -B -m extensions.bridge.compare
lean -DwarningAsError=true extensions/bridge/Bridge.lean
lean -DwarningAsError=true extensions/bridge/Cuts.lean
```

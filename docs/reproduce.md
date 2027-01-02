# Reproduce the study

The source checkout includes the programs, generated test cases, derived workload proposals and compact evidence. It omits original archive inputs, temporary forecast records, cached builds and release binaries. Python 3.11 or later is required. Replays use the standard library unless a tool is named separately.

## Offline checks from Git

```sh
python3 -B -m tools.demo
python3 -B -S -m fork qualify examples/accelerator --out work/first
python3 -B -S -m tools.verify_release --examples
python3 -B -m unittest discover -s tests -t . -v
```

A quick check of one result is `python3 -B -S -m fork qualify-check examples/accelerator results/accelerator/decision.json`. The examples suite also checks the saved transient bounds, calibration prices, counterexamples, response tables, recorded simulations and workload studies. Some numerical search tests skip without NumPy and SciPy. Install with `python3 -m pip install .` in a new virtual environment for fresh searches. Generated files use exclusive creation. Use a new folder if changing any input.

## Shared calibration

Run the [drift and broken-link tests](../extensions/bridge/README.md#reproduce-the-checks) from this checkout. The simulator, calibration price checker and two Lean developments need no original measurements. The BIT-EIS comparison uses restored inputs. It replays measurements already in the licensed archive under a new synthetic decision problem. The [research note](../paper/Calibration.md) gives the assumptions, negative result and comparison counts. The portable evidence application includes the `bridge` subcommand. The core wheel and smaller `fork.pyz` omit the extensions.

## Reuse of measurements

The [companion note](../paper/Transfer.pdf) uses additional calculations under [extensions](../extensions/README.md). Run `make evidence` to build the extended portable CLI and check the constructed pair. This executable keeps the core command set. It adds the panel and single-job checks. The original package version and core zipapp are unchanged. Recheck all extension tests with `python3 -B -S -m unittest discover -s extensions -t . -v`. The [single-job](../extensions/order_margin/README.md) and [portfolio](../extensions/order_prices/README.md) guides list the numerical and Lean checks and the separate acquisition contracts.

The [mechanical control](../extensions/controls/README.md) checks a hidden relaxation mechanism and the exact price of an unloaded measurement. The [replica control](../extensions/controls/replicas.md) derives the electrical decision thresholds by hand. Run `python3 -B -S -m extensions.controls.gripper` and `python3 -B -S -m extensions.controls.replicas` from the checkout. The second command builds a temporary app and checks eleven cases. Add `--sweep` for all 117.

Regenerate the note with `python3 -B -m paper.transfer --out work/Transfer.pdf` using the main report’s font and ReportLab dependencies. Add `--svg` only to regenerate the four corresponding tracked figures. The code uses the archived simulation tables and linked source terms. No hardware operation or archive download is necessary.

## Restore the archived studies

```sh
python3 -B -m tools.restore
python3 -B -m tools.restore --download
python3 -B -S -m tools.verify_release --full
```

The first command reports what is missing. The second opts in to 48 pinned public source files and reconstructs historical snapshots, processed inputs and forecast records. Read the rights table first. The loader checks size and digests. Historical BIT data use a restricted parser. No new model or external code is downloaded for execution. Use `--offline` when all the upstream files are already in their documented locations. A complete local research ZIP has those inputs and does not need this step. Running the digest check on a modified checkout cannot attest to previous external custody.

The four extra PPK2 files are optional for both check modes. Use `python3 -B -S -m tools.current_data --download` to verify the entire transformation from the upstream time series into the shared 16 workloads. It reads approximately 231 MB and writes only local compressed copies. The [conversion procedure](../data/current/README.md) identifies the specific records.

## Simulation, formalization and optimization

```sh
python3 -B -S -m tools.verify_release --examples --lean
python3 -B -S -m tools.verify_release --full --lean --spice --native
python3 -B -m tools.transient_examples --search
python3 -B -m bench.current_compare --oracle
python3 -B -m bench.ringing --oracle
```

Lean uses [the pinned toolchain](../lean-toolchain) and the standard library. The full numerical cross-check additionally needs ngspice and a C99 compiler named `cc`. The reference environment used ngspice 47. Fresh deck exports are numerical checks on specific circuits. The algebraic certificates prove the bounds. The last three commands need SciPy. The two independent integer searches use physical slot increments and compare with the stored prices. [Formal boundaries](../proofs/README.md) · [Cost controls](../results/current/README.md) · [Ringing extension](../results/ringing/README.md)

`python3 -B -S -m tools.work_records --record work/my-run.json` preserves a fresh simulator receipt over 80 generated work circuits. `python3 -B -S -m bench.current_score --record work/my-transfer.json` executes all 188 downstream simulations and re-integrates the raw waveforms in `work/my-transfer.json-waves/` before scoring. Pick a new path if interrupted. Old checkpoints cannot substitute for execution. Use `python3 -B -S -m bench.current_ports --record work/my-pilot.json` for four independent pilot captures. Moving these simulations to another ngspice build can change low digits. Recheck threshold decisions and investigate differences before altering a stored record.

## Sources and rights

| Origin | Terms and use |
|---|---|
| [BIT-EIS](../data/bit/README.md) | MIT. Archived spectra and derived loss questions. |
| [Panasonic](../data/pulse/README.md) | CC BY 4.0. Pulse and development data. |
| [Leaf](../data/leaf/README.md) | MIT. Independent archived cell. |
| [Samsung](../data/arts/README.md) | CC BY-SA 4.0. Adapted records, tables and corresponding figure data retain these terms. |
| [Sodium](../data/sodium/README.md) | CC0. Retrospective voltage transfer. |
| [OpenThread](../data/current/README.md) | CC BY-SA 4.0. Derived commands and dependent tabulations retain those terms. |

Fork code is under the [MIT license](../LICENSE). The table distinguishes the implementation from the individual measurement sources. No personal or permissioned lab capture should enter source control. The published inputs require no credentials. Repeated conditions reuse physical devices, and no confidence claim should treat these as independent devices.

## Fresh search

```sh
python -m pip install .
python -m tools.demo --solve work/fresh
python -m integrations.agent examples/rail --out work/client --reserve-mohm 1
python -m tools.octaves work/order --count 16 --quality 40 --simulate
python -m bench.scaling --generate --folder work/scaling
python -m bench.seeding --generate --folder work/seeding
```

The local demo's fresh search also executes the two synthetic offline ngspice fixtures. The agent example issues a recommendation and a conditional alternative. On a different optimizer version, a different valid receipt may be returned. Request new readings against its digest. Never reuse a response bound to an old proposal.

## Original comparisons

| Panel | Predictions lock SHA-256 |
|---|---|
| BIT-EIS | `e700a49fa84478d8a4d1d3b96dffc42278055f99503aea81c3538881822e70d9` |
| Board stress | `e62e16cb3b94bd2e6c322a97d88d165e4e6084219e8624278e36c2a86c179c83` |

```sh
python -B -m bench.analyze
python -B -m bench.score_boards --expected e62e16cb3b94bd2e6c322a97d88d165e4e6084219e8624278e36c2a86c179c83
python -B -m bench.accounting --instrument
python -B -m bench.paired
```

The third command loads SciPy and independently counts the fitted controls. For byte-for-byte registration, [the archived sources](../results) pin the earlier versions. The current checker accepts those receipts after fixes. See [research/errata.md](../research/errata.md) for accounting and reproduction corrections.

To run a new comparison use a fresh folder. Preserve its first registration and resulting lock. Do not pass a digest from the original study to a different run.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m bench.experiment freeze work/repeat-bit
python -m bench.fixtures --generate --folder work/repeat-boards
python -m bench.boards --folder work/repeat-boards
```

Each forecast step prints its digest. Record those in the local variables `BIT_LOCK` and `BOARD_LOCK` before revealing results. A genuinely blind evaluation needs external custody.

```sh
python -m bench.experiment score work/repeat-bit --expected "$BIT_LOCK"
python -m bench.analyze --folder work/repeat-bit --expected "$BIT_LOCK"
python -m bench.score_boards --save --folder work/repeat-boards --expected "$BOARD_LOCK"
```

Re-running a generator with the same path checks completed records before continuing. If a source, split or environment changed, use a different output path. The routines refuse to overwrite differing files. Never edit a frozen registration to force a match.

## Exploratory diagnostics

```sh
python -m bench.spectrum --generate --folder work/spectrum
python -m bench.transfer --generate --folder work/transfer
python -m tools.archive_handoff
python -m tools.escape
python -m bench.limits
python -m tools.compile_curve
```

The spectrum diagnostic intentionally sees the full sweep after scoring. The transfer experiment reuses the original measurement choices and separately tests the 24 unidentified LFP sweeps. The remaining checks cover an archive handoff, a post-score simulated failure and analytical prices near every transition. They are not new primary results. The exact task, costs and limitations are in [the battery plan](../research/benchmark-plan.json), [board plan](../research/boards-plan.json), [transfer plan](../research/transfer-plan.json) and [audit](../EXPERIMENT_AUDIT.md).

The report is generated from [editable Markdown](../paper/Fork.md) by `python -m paper.render`. It needs ReportLab and the DejaVu family supplied with Matplotlib. Set `FORK_FONT_DIR` to its TTF directory to avoid importing Matplotlib. The twenty-four figures use the archived results and explicit mathematical constructions.



## Pulse evidence and integer implementations

The [pulse study](../results/pulse/findings.md), [separate cell](../results/leaf/findings.md) and [monitoring study](../research/stream.md) are different questions. The project ships the exact files for all three. Use `python -m tools.study_check --full` for this part alone. The restricted MATLAB reader uses the standard library. With SciPy installed, `python -m tools.read_pulses --scipy` cross-checks every time, current and voltage sample against a second decoder.

The original pulse locks include the entire v0.2 package initializer, including its version string. The small [replay wrapper](../tools/legacy.py) checks that source byte for byte and starts an isolated process using the original initializer. Current package metadata stays untouched. The commands below repeat deterministic stages in new directories. A digest from the previous command must be supplied at each transition. If working with a different version of the code or source, investigate a changed digest before proceeding. These examples use the deposited source pins.

```sh
python -m tools.legacy bench.pulse train --folder work/cold
python -m tools.legacy bench.pulse assign --folder work/cold \
    --expected b2c52e60f73677af0a9485e743c9f6e6cec449d93e5979c7ec7b76b4c5544344
python -m tools.legacy bench.pulse forecast --folder work/cold \
    --expected 71a6d103ed388054cc7b0eb6853838d3a93e9a62c1e78b66464d2122280dec5a
python -m tools.legacy bench.pulse_score --folder work/cold --deep --save \
    --expected 32f1eae866996e1eb79c86dda04a3d8665d26ee46c77aa0d776357bc82ba21bb
python -m tools.legacy bench.leaf assign --folder work/another
python -m tools.legacy bench.leaf forecast --folder work/another \
    --expected 12231030a796e8bfeea05edb7c3dfd66e4b27d3992e8a7b049e8c612fa35b5ad
python -m tools.legacy bench.leaf_score --folder work/another --deep --save \
    --expected a87be02a875bab4f1512e246f710bf4a5fcb66762c00ee0ec90229cbf82b3d12
```

The Leaf comparison indexes the frozen Panasonic development table in `results/pulse`. The timing and ADC comparisons reference the original cohort and original upstream artifacts even when saving into a different output folder. This prevents a newly generated optimizer profile from being silently substituted into an old timing claim.

```sh
python -m bench.reprice --generate --folder work/retrospective
python -m bench.stream --generate --folder work/stream
python -m bench.clocked assign --folder work/clock
python -m bench.clocked read --folder work/clock \
    --expected e9f02262abd9346204db26ce821b1c50e175fd0533888fc08d2ab957132cac17
python -m bench.clocked score --folder work/clock \
    --expected 1912b46d394353214204cb66b9e786deec6d061eb5dff24dd33e885618a304e0
python -m bench.firmware --generate --native --folder work/integer
python -m bench.digital --generate --native --folder work/digital
python -m bench.code_tree --generate --native --folder work/tree
python -m tools.short_score --native
```

The two clock digests assume a matching numerical solver and source. New forecasts can be equivalent without matching these pins. To repeat the native tests on the published inputs and save a dated host build record, use `python -B -m tools.native_audit --record work/host.json`. The stored [native ledger](../results/native.json) covers compiler calls, sample and answer digests, and observed process exits. Checking it by itself does not execute C. `python -B -m tools.verify_release --native` runs the actual builds. Both use `cc` with C99 at optimization levels 0 and 2. The supplied receipt records a local host run. No embedded device was tested.

## Search ablations

`python -m bench.seeding --generate --folder work/new-seed` runs all 45 assignments with the corrected point counts. `python -m bench.matched` verifies the historical corrections. `python -m bench.detune --generate --folder work/new-shift` runs the second 80-assignment comparison. Keep one BLAS thread as above. Timings are measurements, so expect new timing values. Recheck the signed decision, not equality of a new timing digest. [Protocol and outcomes](../research/seeding.md)

## Reset instruments and schedule trade-offs

[Complementary meters](meters.md), [timestamped input](waveforms.md) and the [six-network evaluation](../results/reset/README.md) are reproducible from the checkout. The last two commands here are optional numerical replications and need SciPy. They require new destinations and can be much slower than replay.

```sh
python3 -B -S -m tools.reset_cases
python3 -B -S -m bench.reset_score
python3 -B -S -m bench.delay_compare
python3 -B -m bench.reset_oracle --record work/new-meter-comparison.json
python3 -B -m bench.delay_compare --solve work/all-delays.json
```

The first command checks the synthetic choices, both acquired branches, all stored decision endpoints, benchmark records and 57 additional typed claims. `--examples` in the main verifier checks the timing summaries. `--full` also checks every endpoint of the price curves. Use `python3 -B -m bench.reset_study --generate work/new-menu` to repeat the search from the recorded pilots. Use `python3 -B -m bench.delay_compare --generate work/new-menu` for fresh cost curves. The integer solver may produce a different feasible schedule. Compare the price, assumptions and coverage after checking the new proof.

The first high-rate studies and the later instrument comparison share adapted OpenThread inputs. [Current exports](../data/current/README.md) identify their license. The associated results in `results/reset` and timing figure M3 are CC BY-SA 4.0. Estimates for the new ladder and inductive circuits are simulations. Real recordings require new permission for use and for publication.

## Build portable artifacts

From a restored checkout, use a Python environment with pip, setuptools and wheel. The source archive includes the restored historical data, code licenses, certificates and printed report. The four optional high-rate current files stay local. The CLI archive contains small illustrative examples. Use separate output paths to keep runs immutable.

```sh
python3 -B -m tools.distribute --out work/release --component all
python3 -B work/release/fork.pyz demo
python3 -B work/release/fork.pyz example work/kits
python3 -B -m tools.inspect_package --folder work/release --full
```

Rebuilding the report needs ReportLab, Pillow, pypdf, Poppler’s `pdftoppm` and the DejaVu font family. Set `FORK_FONT_DIR` to the folder of TTF files if they are unavailable through Matplotlib or the standard system directory. Use `python3 -B -m paper.render --out work/Fork.pdf` and `python3 -B -m paper.validate --pdf work/Fork.pdf --out work/rendered`. The report deliberately ships in both [source](../paper/Fork.md) and [print](../paper/Fork.pdf) forms.

## Clean-room consumer test

To check a local release directory with the application, wheel, ZIP, manifest and checksums, run `python -B -m tools.inspect_package --folder release --full` from the builder's checkout. Supply `--pip-python` and `--numerical` with absolute Python executable paths to add a fresh isolated wheel installation, numerical search and independent zipapp check. A source ZIP already contains its own manifest, portable CLI and wheel. Extract it and run `python -B -S -m tools.verify_release --full` from the extracted root to avoid site packages entirely.

## History-dependent responses

The [history results](../results/carryover/README.md) use derived workloads already in Git. Run `python3 -B -S -m tools.carryover_cases` to replay the small examples, the 97 new typed facts and the separate order control. `python3 -B -S -m tools.verify_release --full` additionally reruns the complete stored price and outcome studies after the earlier archival inputs have been restored. To regenerate the new plans use distinct destinations. The following commands work from a public source checkout.

```sh
d=work/history-run
python3 -B -S -m bench.carryover_orders --save "$d/orders.json"
python3 -B -S -m bench.carryover_compare --orders "$d/orders.json" --save "$d/controls.json"
python3 -B -S -m bench.carryover_score --orders "$d/orders.json" --save "$d/score.json"
python3 -B -S -m bench.conditioning --save "$d/charge.json"
python3 -B -S -m bench.revisit --folder "$d" --save "$d/revisit.json"
python3 -B -S -m bench.opportunity --save "$d/opportunity.json"
python3 -B -S -m bench.history_reference
```

Each stage pins its source or checks its input cohort. The optional policy reads the deposited primary records, including the paid measurement sequence. The separate reference reads the deposited results too. Compare each generated file to its corresponding `results/carryover` file. All new outcome voltages are synthetic. The associated derived data and Figure H3 retain the [OpenThread source terms](../data/current/README.md).

The history-control implementation imports no Fork package. It recomputes the order, membership of the simulated contrast in the required error interval, cover counts and conditional releases. It takes the checked cold upper response as an input. This is computational cross-checking within the project. No independent group has supplied a validation result.

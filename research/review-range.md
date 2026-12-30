# Audit of range prices and transient evidence

Two fresh read-only reviews returned **WARN**. The first covered 67 pinned artifacts. A 38-file follow-up covered the changes to history limits, simulated receipts and common readings. These are provisional readings by the same model family as the implementation. The reviewers received no hardware. The [machine-readable history](../EXPERIMENT_AUDIT.json) identifies the snapshots. The first invocation of the second review returned no verdict. A fresh invocation completed it.

## What was checked

The first reader independently reconstructed all 14,486,912 source samples and 16 commands, confirmed the 128 original and later certificate digests, and checked peak classifications, schedule constraints, charge, costs, and returned decisions. The follow-up replayed both sets of 64 proofs, recomputed the shared readouts and constraints, and checked the altered-record tests. Neither reader re-executed the integer optimizer, the formal proofs or the circuit simulator. One used the supplied file registry in place of reloading upstream measurements. The separate local executions are engineering checks by the authors.

Both reproduced the 15.1 mA order, the 9,200 versus 9,700 pC obstruction and the four-slot recovery. The first study had 31 orders, three range shortfalls, 14 impossibilities and 16 unpriced ringing jobs. The retrospective extension resolved 14 ringing prices and ruled out two within range. All 16 simulated linear passes on the original loads were overturned by a deliberately hidden law.

The external current files are inputs. Derived schedules, proof exercises and constructed observations are synthetic proxies. Voltage responses from state evolution and ngspice are simulations. All 188 original comparisons are supported, covering 174 distinct decks. The largest discrepancy was about 0.00001249 mV. These counts do not represent independent physical trials.

## What changed

- **A request could exceed history capacity.** The [checker](../fork/trace_check.py) now reserves capture and slot space and screens representable magnitudes. An aborted or wholly missing capture costs its posted fee. [New tests](../tests/test_range_receipts.py) also cover a numerically extreme trial and a return outside the representable precision.
- **Archived simulator metadata could be altered.** The archived run, proposals and solver outcomes now have [separate pins](../bench/receipt_pins.py). The follow-up found that an apparently fresh run could still be satisfied by substituting earlier stage files. [Fresh runs](../bench/current_score.py) always execute the entire set, preserve local waveform bytes, and check the integration against them. A complete rerun generated 188 and reused zero. No hash proves the history of an upstream experiment.
- **The guarantee count was being asked to stand in for realized results.** A separate [shared scheduler](../bench/common_outcomes.py) checks 48 jobs in 12 deterministic conditions for five policies, plus 31 jobs in the same conditions for three schedule choices given identical readings. The [full linear table](../results/current/README.md#shared-readout-and-scheduling-controls) shows that maximum current released 31 to 34 jobs. Fork released 31. This table was added after review. Each of the twelve saved digests covers the complete mapping for one condition.
- **Proof depth in the workload grid was limited.** The integer cross-checks took 344 and 144 solves. All actual lower proofs closed at one node. [Separate tests](../tests/test_review_range.py) require a weighted contradiction or a split. These tests establish coverage of code paths, without establishing how often they will scale.
- **Generalization remains open.** The device recordings were public, the designs depend on related workloads and the circuit menu was synthetic. There was no independently sequestered physical device. Measurement access was shared, computational effort varied.

These reviews apply to the original workload and ringing assessments. The later bounded-readback portfolio and timestamp importer require their own evaluation.

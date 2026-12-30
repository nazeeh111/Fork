# Go from a scope export to a checked voltage interval

`fork scope` reads irregular CSV samples of calibrated current and voltage. It bounds the **mean** voltage over each time slot under a declared error and slew model. It never averages across a switching edge. If the data contradict a held current or a maximum slew, the job stops.

## Run an entire local example

```sh
python3 -B -S -m tools.scope_demo work/scope
job=work/scope
python3 -B -S -m fork scope "$job/pilot.json" "$job/pilot.csv"
python3 -B -S -m fork qualify "$job" --menu "$job/meters.json" --out work/s1
python3 -B -S -m fork qualify "$job" --menu "$job/meters.json" --using work/s1/decision.json \
  --reading "$job/linear-1.json" --out work/s2
python3 -B -S -m fork qualify "$job" --menu "$job/meters.json" --using work/s2/decision.json \
  --reading "$job/linear-2.json" --out work/s3
python3 -B -S -m fork qualify-check "$job" work/s3/decision.json --menu "$job/meters.json" \
  --reading "$job/linear-2.json" --profile work/s3/verified.csv --gate
```

The [generator](../tools/scope_demo.py) creates synthetic CSV exports in seconds, amperes and volts with a 1.2 V reference. The pilot uses 14 interior samples. It excludes two boundary samples. The retained current is 0.99 ± 0.01 mA. The two mean drops are 0.97 and 0.48 mV with a common radius 0.0094025 mV. Inspect the exact intervals with `--json`.

## Map a recording

By default the three columns are `time_ns,current_ma,drop_mv` in any order. A `columns` object can map named channels and apply a known affine transformation. In the example a reading of 1.199 V becomes a positive 1 mV drop. Supply any clock origin in the transformed units. Unused columns do not contribute. Header names must be distinct, timestamps strictly increasing, and channel values finite. Use decimal values for calibrated channels. Limits are 20 MB and 200,000 rows per CSV.

```json
{
  "format": "fork.scope/1",
  "kind": "impulse",
  "source": "synthetic",
  "reference": "Generated two-slot case",
  "start_ns": 0, "slot_ns": 100, "slots": 2,
  "time_error_ns": "0.1", "max_gap_ns": 20,
  "voltage_error_mv": "0.009", "current_error_ma": "0.01",
  "slew_mv_per_ns": "0.0001",
  "columns": {
    "time_ns": {"name":"Seconds", "scale":1000000000, "offset":0},
    "current_ma": {"name":"Current (A)", "scale":1000, "offset":0},
    "drop_mv": {"name":"Supply (V)", "scale":-1000, "offset":1200}
  }
}
```

The slot duration must equal that of the job. Specify a positive held current in the first slot. The impulse contract requires the external fixture to force **exact zero** incremental current afterward. The code checks that each tail sample is compatible with zero. An uncertain nonzero tail needs the more general [history input](trace.md). For already reduced impulse data use `impulse_error_ma` for a common uncertain first-slot magnitude. The separate `current_error_ma` history field models general per-slot uncertainty. They cannot be combined on a single historical capture.

In the job's `history` array put `{"id":"pilot","scope":"pilot.csv","meter":"pilot.json"}`. For a returned one-slot test set `kind` to `reset` and `slots` to one. Use a return manifest such as

```json
{
  "format": "fork.scope-returns/1",
  "parent": "copy the plan_id from the issued order",
  "readings": [
    {"id":"precision","scope":"linear-precision.csv","meter":"linear-precision.json"}
  ]
}
```

References must be ordinary sibling file names. For each valid raw record the reducer preserves the exact per-slot voltage intervals and the common amplitude interval in `acquired`. The verifier uses the intersection with the commanded delivery range. The requested meter error is an upper allowance. It cannot widen a tighter acquired interval. A compatible voltage curve in the returned `observation` includes `fit_ma_mv`, one feasible current and drop per reading. This fits the reduced slot data. It does not assert waveform agreement at every sub-slot time. The verifier expands the manifest again from the independently retained files. Even a byte change that leaves the rounded means unchanged alters the input digest. A return whose derived error exceeds its offer consumes the charge and stops. If a raw record cannot be reduced, preserve it and register an abort through the [ordinary return contract](meters.md). No free replacement acquisition is assumed.

After a waveform return, the next template keeps all earlier file descriptors. Fill the next entry with the new descriptor or an ordinary operator-supplied reading. Save the manifest alongside the original waveform and metadata files. An ordinary first measurement can also appear in a subsequent raw manifest. For an early stop use the ordinary abort fields at the corresponding position.

The command-line checker and the JSON-lines interface reject pasted `acquired` fields. Supply the original descriptors at the file boundary. An expanded Python object from `fork.scope.read_returns` is a local calculation on caller-supplied inputs. Trust in it requires independently repeating the file reduction. Use the original job folder for each file-based check. A saved expanded proof alone is insufficient for a waveform-backed claim.

For laboratory files select `permissioned` in the job and every metadata file. Include `approval` with `local_permission`, `quality_checked` set to true, `calibration`, and `raw_sha256` matching that exact CSV. If a pre-export was needed, keep a custody record linking the acquisition to that CSV. Raw files and identity maps stay with the lab. The checker cannot authenticate claims of permission.

## Why a trapezoidal average alone can be misleading

Let the voltage slew within a slot be bounded by L and the instrument's voltage error by e. Exclude samples whose clock interval could cross an edge. Inflate each remaining voltage error by L times the timing uncertainty. At time t, each observation supplies an upper cone and a lower cone. The minimum upper cone and the maximum lower cone are themselves admissible functions for the inflated boxes if the boxes are consistent. Their integrals give the sharp range for those boxes. Inflation can enlarge the original joint timing model.

For a gap d with upper endpoint heights a and b, the area above their straight interpolation is

$$
\frac{(Ld)^2-(b-a)^2}{4L}.
$$

At zero slew the admissible signal is constant. At each outside edge the last cone extends to the actual slot boundary. The algorithm uses two passes after reading the sorted samples. If a reading contradicts the lifted envelope, the model is inconsistent. If the largest nominal timestamp gap including either endpoint exceeds the approved allowance, the reduction fails. For display and tolerance checks the returned centers are rounded to the input grid and radii are rounded outward. The exact intervals are retained separately and control the decision.

Two equal readings of 1 mV at 2 and 8 ns in a 10 ns slot with a 1 mV/ns slew limit and no voltage error admit means from −0.3 to 2.3 mV. This is why a pair of flat sample values cannot establish a flat waveform. The slew and held-current hypotheses must be justified independently. They cannot be inferred from a sparse trace or an instrument's nominal bandwidth alone.

[Exact reducer](../fork/scope.py) · [Intersection-based tests](../tests/test_scope.py) · [Validation protocol](trace-protocol.md)

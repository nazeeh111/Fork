# BIT-EIS provenance

The source is [LinZK-BIT's public dataset](https://github.com/LinZK-BIT/bit-eis-vary-temperature-dataset/tree/86391c2a8bec9f64a256baef891c6585c69eab84), under its [original MIT license](LICENSE). The numerical measurements belong to that study. Fork recorded no new battery trial.

Zhenkang Lin, Jing Yang, Chunyu Li, Shilong Wang, Wenzhong Cong, Teng Li, Lin Qi, Kening Sun and Cheng Fan. [Fuzzy physics-informed thermal diagnostics via non-invasive frequency-domain signature distillation in high-energy-density batteries](https://doi.org/10.1016/j.jechem.2025.08.018), Journal of Energy Chemistry, 2025.

- Upstream revision `86391c2a8bec9f64a256baef891c6585c69eab84`. The data file originally named `bit_eis.pkl` is preserved as `bit_eis.bin`, SHA-256 `44d9c185fc17d918df7d15ee26b36e1c2d5d962ff7daf6a4a93bc73324f1f9e6`.
- The verifier and benchmarks use only the normalized CSV files and JSON index. **Never use pickle.load on the source.** The [pinned data-only reader](../../tools/read_bit.py) checks its digest then parses a restricted opcode set without importing archive globals or running archive functions.
- The upstream field is the negative imaginary part in ohms. We negate it once, multiply both components by 1,000 and keep the measured frequency and a sequential index. There is no smoothing, photography or fitted target.
- There are 211 sweeps. The 80 development and 71 assessment sweeps have disjoint cell-identifier suffixes. The two incomplete sequences, g09-r01 and g13-r01, each have 41 samples instead of 51. All ten omitted points are below 1 Hz. The assessment comparison uses no frequency below 1 Hz.
- The 60 remaining sweeps are kept separately. A post-score sensitivity uses the 24 LFP sweeps labeled by charge state. Their physical identity may overlap. They are not new independent rigs. The other 36 have different cells and frequency schedules.
- In the release, measured complex observations remain archive data. Proposed loads, tolerances, counterexample networks, probe permissions and cost credits are constructed evaluation inputs. No loaded-circuit response was recorded. Do not use this research package to select battery operating limits.

Regenerate byte-identical data in a new empty directory with `python -m tools.bit_data data/bit/bit_eis.bin work/converted`. The original records stay in `data/bit`.

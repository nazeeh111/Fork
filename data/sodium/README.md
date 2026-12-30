# Cross-chemistry evaluation

[MaxMax-embedded, Hakadi 18650 sodium-ion experiments](https://github.com/MaxMax-embedded/hakadi_soidum_ion_18650/tree/a13c42d6191927a813bdb9e4ea525579c1c8a130), accessed 29 December 2026. The author explicitly releases measurement data under [CC0 1.0](LICENSE.txt). We use all eight discharge and charge files in [the HPPC directory](https://github.com/MaxMax-embedded/hakadi_soidum_ion_18650/tree/a13c42d6191927a813bdb9e4ea525579c1c8a130/Measurement_Data/HPPC_Test). The numerical analysis selects discharge windows. No third-party hardware or control software runs.

The [index](index.json) pins the commit, URLs, raw sizes, Git blob identities and SHA-256 digests. Each CSV is losslessly gzipped in the offline copy. A Git checkout contains the index, license and this note. Use `python -B -m tools.restore --download` at the project root to recreate omitted files locally. No measurements were acquired for this project.

See the [frozen evaluation protocol](../../research/sodium-plan.json). Three different identifiers occur across eight files. One cell has five files. Early indexing is based on recorded row count. Timing, current, loading and calibration differ from the development study. Do not infer calibration or an electrical limit from this experiment.

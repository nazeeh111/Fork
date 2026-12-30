# Samsung 30Q independent pulse split

ARTS-Lab, [Dataset Electrothermal Deformation Characterization for Samsung 30Q Cell](https://github.com/ARTS-Laboratory/Dataset-electro-thermal-mechanical-characterization-for-Samsung-30Q/tree/aa8953e02d925a3308d1690ffb7c123a46b23206), accessed 29 December 2026. This subset uses every CSV in [HPPC dataset 2](https://github.com/ARTS-Laboratory/Dataset-electro-thermal-mechanical-characterization-for-Samsung-30Q/tree/aa8953e02d925a3308d1690ffb7c123a46b23206/data/HPPC/dataset-2). The authors describe April 2025 tests on three cells. These are processed experimental records, with state of charge added and missing values removed upstream. Sampling timestamps are absent.

The original files are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [The original license](LICENSE.txt) is included. Each CSV is losslessly compressed here as `.csv.gz`. The [index](index.json) lists the pinned commit, path, upstream Git object identifier, raw byte count and SHA-256 for each uncompressed file. To check this subset against GitHub use `python -m tools.read_arts --download work/arts-copy`. Reading the packaged data never requires network access.

Fork selects discharge rows and converts recorded voltage to integer microvolts. Any adapted measurements and their tabulations in `results/arts` are also released under CC BY-SA 4.0. Implementation code has the project's MIT license. This project has no affiliation with or endorsement from ARTS-Lab. Do not infer device safety, calibration, uniform time steps or reproducible chemistry from the benchmark.

See [the frozen study plan](../../research/arts-plan.json) for the operating question, error model, paid readings and new-device holdout.

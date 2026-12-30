# OpenThread load provenance

The source is [xaver-zak, OpenThread Sleepy End Device power consumption](https://github.com/xaver-zak/openthread-sleepy-device-power-consumption/tree/a3daa2934e9096a821c4158ce92ae907c8236561/power_profiler_kit_II). The [index](index.json) identifies four PPK2 current exports, the original license, revision, sizes and hashes. The source is distributed under [CC BY-SA 4.0](LICENSE.txt). The adapted load data and their dependent study tables in [current](../../results/current), [ringing](../../results/ringing) and [reset](../../results/reset) carry that license. The Fork code is separately MIT licensed. No endorsement is implied.

The repository excludes raw captures, native sessions and packet data. The [reconstruction](../../tools/current_data.py) retrieves the four current CSVs only with explicit `--download`. Each row holds a time in ms and a measured current in microamperes. The data include 3,838,464 ESP32-H2 rows, 2,689,376 nRF52840 rows and 3,749,984 plus 4,209,088 nRF5340 rows. All 14,486,912 records have the expected 0.01 ms cadence within their respective files.

The transformation first partitions consecutive 20-sample averages into four contiguous groups per file. It selects each group's first highest average and places a 12-bin window around it. It clips negative averages to zero, rescales the peak to 50 mA, rounds half upward to whole mA and appends four idle slots. Incomplete final groups of fewer than 20 samples are excluded. The 16 outputs are **new digital load proposals**. They are unsuitable as a replacement for the original measurements. No measured voltage outcome accompanies them in this study. The four original rails, two added networks, prices, evidence tolerances, failure mechanisms and deadlines are simulated or specified. Figures D and M3 in the report use results derived from these proposals.

```sh
python3 -B -S -m tools.current_data --download
python3 -B -S -m tools.current_data
```

The first invocation stores verified compressed copies under the ignored `work/open-current` directory. It fetches about 231 MB of CSVs. Both invocations must reproduce [the transformed commands](../../results/current/loads.json). The source revision and [predefined procedure](../../research/calibration-plan.json) are checked before conversion.

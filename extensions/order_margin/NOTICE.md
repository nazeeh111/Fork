# Fork order sensitivity audit

The extensions build on the Fork 0.4.0 core at commit `3785efbaeabaa8ab2c07080dc5946767c9aca1e5`. Code and Lean source are MIT licensed. The included examples, dependent tables and their adaptations use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See the [code license](../../LICENSE) and [data license](../../data/current/LICENSE.txt) in the checkout. The portable program contains both texts.

The proposed currents adapt [xaver-zak, OpenThread Sleepy End Device power consumption](https://github.com/xaver-zak/openthread-sleepy-device-power-consumption/tree/a3daa2934e9096a821c4158ce92ae907c8236561/power_profiler_kit_II). Fork averaged the currents in 20-sample bins, selected high-current windows, clipped, normalized, rounded and padded the profiles, then optimized a charge-preserving revision against simulated networks. The archive's voltage responses, uncertainty radii and costs in this audit are simulated or specified. This audit computes new conditional resistance margins and measurement counts. The cited source provides no physical validation of these results. No endorsement is implied.

Refer to `data/current/README.md` and `data/current/index.json` in Fork for source digests and the transformation. Raw time series are excluded. No hardware is accessed or controlled.

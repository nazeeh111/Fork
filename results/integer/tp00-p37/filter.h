/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 0caaa1eda50b6462f2170d5903186dc53a1df16fcab403524f1dafa0a73c72af
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_0CAAA1EDA50B6462_H
#define FORK_FILTER_0CAAA1EDA50B6462_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_0caaa1eda50b6462(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3586270 || pilot_uv != 3377030) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(445)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(579) * (int64_t)codes[1];
    return (score > (-INT64_C(423705)) ? 1 : 0)
         | (score < (-INT64_C(422525)) ? 2 : 0);
}
#endif

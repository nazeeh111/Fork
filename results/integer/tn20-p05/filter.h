/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract f3f64f8761f0ff318cac3682ed4f93c816692757be0e362ace8b86d2d068260d
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_F3F64F8761F0FF31_H
#define FORK_FILTER_F3F64F8761F0FF31_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_f3f64f8761f0ff31(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4049510 || pilot_uv != 3693560) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(6285)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(10099) * (int64_t)codes[1];
    return (score > (-INT64_C(11775491)) ? 1 : 0)
         | (score < (-INT64_C(11772607)) ? 2 : 0);
}
#endif

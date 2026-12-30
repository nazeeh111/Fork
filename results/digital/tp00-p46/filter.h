/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract c07e5159623c85234e4198791bf3aec3a2144066fa06c989f003febc4dec516c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_C07E5159623C8523_H
#define FORK_FILTER_C07E5159623C8523_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_c07e5159623c8523(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3483330 || pilot_uv != 3344860) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(715)) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1333) * (int64_t)codes[1];
    return (score > (-INT64_C(2008819)) ? 1 : 0)
         | (score < (-INT64_C(2008341)) ? 2 : 0);
}
#endif

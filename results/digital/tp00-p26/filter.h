/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 9f6ef8b3211964a2c641628f5b711c9a5710cc06fd7e04c068ec79f36286421c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_9F6EF8B3211964A2_H
#define FORK_FILTER_9F6EF8B3211964A2_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_9f6ef8b3211964a2(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3734250 || pilot_uv != 3636300) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(29751)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(35785) * (int64_t)codes[1];
    return (score > (-INT64_C(17755981)) ? 1 : 0)
         | (score < (-INT64_C(17755911)) ? 2 : 0);
}
#endif

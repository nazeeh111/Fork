/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract ceb192488b8d4aad0470f42eabb72b2ea3acdf7f47ffdf50fd9f2d45cb00e2ad
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_CEB192488B8D4AAD_H
#define FORK_FILTER_CEB192488B8D4AAD_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_ceb192488b8d4aad(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3572760 || pilot_uv != 3393110) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(1781)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(2315) * (int64_t)codes[1];
    return (score > (-INT64_C(1685718)) ? 1 : 0)
         | (score < (-INT64_C(1681407)) ? 2 : 0);
}
#endif

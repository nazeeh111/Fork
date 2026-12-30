/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 7260f281dc5cbdb7d786a0963e78ed478b54d6429872d051f0e56db3c5419202
 * Tick period 500 ms. One code step = 50 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_7260F281DC5CBDB7_H
#define FORK_FILTER_7260F281DC5CBDB7_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_7260f281dc5cbdb7(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3825610 || pilot_uv != 3497340) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 100000) return -1;
    score -= (-INT64_C(112821)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 100000) return -1;
    score -= INT64_C(149323) * (int64_t)codes[1];
    return (score > (-INT64_C(2288429140)) ? 1 : 0)
         | (score < (-INT64_C(2288413573)) ? 2 : 0);
}
#endif

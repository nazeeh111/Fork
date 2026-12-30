/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 94bb25f9fbf9ebb9f803478c6d7f7d8bc4b8cb55d5e310e5815c8cce4ca80ce9
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_94BB25F9FBF9EBB9_H
#define FORK_FILTER_94BB25F9FBF9EBB9_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_94bb25f9fbf9ebb9(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3931130 || pilot_uv != 3713510) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(6679)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(9705) * (int64_t)codes[1];
    return (score > (-INT64_C(18100991)) ? 1 : 0)
         | (score < (-INT64_C(18089632)) ? 2 : 0);
}
#endif

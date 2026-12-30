/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 628674fc0204ebea9ebc5b7cd6fc7ca62444e5accaf287a96b4335343a60d632
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_628674FC0204EBEA_H
#define FORK_FILTER_628674FC0204EBEA_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_628674fc0204ebea(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4038580 || pilot_uv != 3579040) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(105323)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(156821) * (int64_t)codes[1];
    return (score > (-INT64_C(161086203)) ? 1 : 0)
         | (score < (-INT64_C(161078656)) ? 2 : 0);
}
#endif

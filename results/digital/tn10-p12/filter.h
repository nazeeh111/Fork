/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 0b38f8e5507e61ccce7ac6dd2ecce2cadb6b982c13d886a97c54734704731976
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_0B38F8E5507E61CC_H
#define FORK_FILTER_0B38F8E5507E61CC_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_0b38f8e5507e61cc(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4032140 || pilot_uv != 3631160) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(21) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(203)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(288) * (int64_t)codes[2];
    return (score > (-INT64_C(336113)) ? 1 : 0)
         | (score < (-INT64_C(335796)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 6259f0fa9a5b1cf63f14382e3e1e5374b3d3b87987746ce3182fa49b970142cd
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_6259F0FA9A5B1CF6_H
#define FORK_FILTER_6259F0FA9A5B1CF6_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_6259f0fa9a5b1cf6(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 3931130 || pilot_uv != 3713510) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(55) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(428)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(541) * (int64_t)codes[2];
    return (score > (-INT64_C(539875)) ? 1 : 0)
         | (score < (-INT64_C(539757)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 802918a53bfe5ae6f5362ef3b6c175316183b5f1f49bfa2e2abd11fa02e0d3a0
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_802918A53BFE5AE6_H
#define FORK_FILTER_802918A53BFE5AE6_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_802918a53bfe5ae6(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3645460 || pilot_uv != 3547520) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(439)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(585) * (int64_t)codes[1];
    return (score > (-INT64_C(457494)) ? 1 : 0)
         | (score < (-INT64_C(457330)) ? 2 : 0);
}
#endif

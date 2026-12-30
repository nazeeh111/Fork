/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 22d2aed3243a7ca8d2cdcb165f1280f5236040a9b256eaee2b823e35c9a0ced2
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_22D2AED3243A7CA8_H
#define FORK_FILTER_22D2AED3243A7CA8_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_22d2aed3243a7ca8(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3825610 || pilot_uv != 3497340) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(205)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(307) * (int64_t)codes[1];
    return (score > (-INT64_C(323137)) ? 1 : 0)
         | (score < (-INT64_C(319903)) ? 2 : 0);
}
#endif

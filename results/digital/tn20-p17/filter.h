/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract fe31bf31afcc8acdce62aba74f645335731770754a2f97ed5018002020ac071f
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_FE31BF31AFCC8ACD_H
#define FORK_FILTER_FE31BF31AFCC8ACD_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_fe31bf31afcc8acd(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3790870 || pilot_uv != 3502480) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(205)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(307) * (int64_t)codes[1];
    return (score > (-INT64_C(322098)) ? 1 : 0)
         | (score < (-INT64_C(319910)) ? 2 : 0);
}
#endif

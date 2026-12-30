/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 51a9812d0a05a4ee6e8ac1e74357ee0bfa06f60ffded2483093b0d265042153a
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_51A9812D0A05A4EE_H
#define FORK_FILTER_51A9812D0A05A4EE_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_51a9812d0a05a4ee(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3698220 || pilot_uv != 3412410) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(419)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(605) * (int64_t)codes[1];
    return (score > (-INT64_C(590223)) ? 1 : 0)
         | (score < (-INT64_C(583726)) ? 2 : 0);
}
#endif

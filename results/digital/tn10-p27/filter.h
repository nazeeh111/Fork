/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 352f04ca873822f252b77c0c8fb00a25e4cb84df8d5337b0de1b9544e2f71484
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_352F04CA873822F2_H
#define FORK_FILTER_352F04CA873822F2_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_352f04ca873822f2(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3728460 || pilot_uv != 3408550) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(419)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(605) * (int64_t)codes[1];
    return (score > (-INT64_C(590731)) ? 1 : 0)
         | (score < (-INT64_C(583726)) ? 2 : 0);
}
#endif

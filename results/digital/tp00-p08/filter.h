/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract e98a0f15215d9fdd30809221c81cfa9687700cc97668a93c81f2a52aca299d9a
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_E98A0F15215D9FDD_H
#define FORK_FILTER_E98A0F15215D9FDD_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_e98a0f15215d9fdd(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4083610 || pilot_uv != 3579690) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(79) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(1739)) * (int64_t)codes[1];
    if (ticks[2] != 8u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(2278) * (int64_t)codes[2];
    return (score > (-INT64_C(1952924)) ? 1 : 0)
         | (score < (-INT64_C(1949982)) ? 2 : 0);
}
#endif

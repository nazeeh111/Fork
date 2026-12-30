/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract a3fa5627e571357f7eed06803a4e440dcfc67061716114634fa0340ac6e5a846
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_A3FA5627E571357F_H
#define FORK_FILTER_A3FA5627E571357F_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_a3fa5627e571357f(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4084260 || pilot_uv != 3923890) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(42) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(205)) * (int64_t)codes[1];
    if (ticks[2] != 10u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(265) * (int64_t)codes[2];
    return (score > (-INT64_C(329309)) ? 1 : 0)
         | (score < (-INT64_C(328112)) ? 2 : 0);
}
#endif

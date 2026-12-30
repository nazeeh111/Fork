/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 484609bd7979273eea7200bc84d4794d502e363bb35b045c40a530c3e7fc1fde
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_484609BD7979273E_H
#define FORK_FILTER_484609BD7979273E_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_484609bd7979273e(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3734250 || pilot_uv != 3636300) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(3707)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(4485) * (int64_t)codes[1];
    return (score > (-INT64_C(4601914)) ? 1 : 0)
         | (score < (-INT64_C(4597792)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract aa13966e4eb845fc5ce1d31b6e00989624506666d39d95dfb9588b27221154e8
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_AA13966E4EB845FC_H
#define FORK_FILTER_AA13966E4EB845FC_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_aa13966e4eb845fc(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4154390 || pilot_uv != 3790070) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(853)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1195) * (int64_t)codes[1];
    return (score > (-INT64_C(1067856)) ? 1 : 0)
         | (score < (-INT64_C(1067180)) ? 2 : 0);
}
#endif

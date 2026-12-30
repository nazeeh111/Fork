/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 70fbf77f931b27bf3b0971f2392b55a0903711f23e7b5e983eab64cc5782b32c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_70FBF77F931B27BF_H
#define FORK_FILTER_70FBF77F931B27BF_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_70fbf77f931b27bf(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3929840 || pilot_uv != 3519210) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(431)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(593) * (int64_t)codes[1];
    return (score > (-INT64_C(512547)) ? 1 : 0)
         | (score < (-INT64_C(509514)) ? 2 : 0);
}
#endif

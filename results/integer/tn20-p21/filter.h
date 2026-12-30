/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract bcf63d2cb76b034a8a1c9e1735aee4c9436ad53571af717054102a56384569fa
 * Tick period 500 ms. One code step = 2 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_BCF63D2CB76B034A_H
#define FORK_FILTER_BCF63D2CB76B034A_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_bcf63d2cb76b034a(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3698220 || pilot_uv != 3412410) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 2500000) return -1;
    score -= (-INT64_C(1824933)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 2500000) return -1;
    score -= INT64_C(2369371) * (int64_t)codes[1];
    return (score > (-INT64_C(855426299339)) ? 1 : 0)
         | (score < (-INT64_C(855425790089)) ? 2 : 0);
}
#endif

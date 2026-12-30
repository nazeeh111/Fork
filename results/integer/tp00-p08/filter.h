/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract df68d80c34bc723579e154ca8bc3ec6b97667d28c43b6860b32bd49a7c1c5d82
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_DF68D80C34BC7235_H
#define FORK_FILTER_DF68D80C34BC7235_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_df68d80c34bc7235(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4083610 || pilot_uv != 3579690) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(3291)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(4901) * (int64_t)codes[1];
    return (score > (-INT64_C(10070467)) ? 1 : 0)
         | (score < (-INT64_C(10070337)) ? 2 : 0);
}
#endif

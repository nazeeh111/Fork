/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 95370c755999f14bc30baf8f3a5ad101c9ff310c8d0d15903ec479dc5408c44d
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_95370C755999F14B_H
#define FORK_FILTER_95370C755999F14B_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_95370c755999f14b(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4042440 || pilot_uv != 3907160) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(1450) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(7143)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(7791) * (int64_t)codes[2];
    return (score > (-INT64_C(6819571)) ? 1 : 0)
         | (score < (-INT64_C(6819141)) ? 2 : 0);
}
#endif

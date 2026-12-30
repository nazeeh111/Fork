/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract c4c18fee768f3f243b52a737832709da8d5c8b996c606cb7984c0d66f5e58ee3
 * Tick period 500 ms. One code step = 200 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_C4C18FEE768F3F24_H
#define FORK_FILTER_C4C18FEE768F3F24_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_c4c18fee768f3f24(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4032140 || pilot_uv != 3631160) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 25000) return -1;
    score -= INT64_C(2199) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 25000) return -1;
    score -= (-INT64_C(14044)) * (int64_t)codes[1];
    if (ticks[2] != 8u || codes[2] < 0 || codes[2] > 25000) return -1;
    score -= INT64_C(16525) * (int64_t)codes[2];
    return (score > (-INT64_C(75033688)) ? 1 : 0)
         | (score < (-INT64_C(75012711)) ? 2 : 0);
}
#endif

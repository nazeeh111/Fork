/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 905df6346925a8a37cc7ea58047573a1c4f311848284b50837332b98cee4dcb2
 * Tick period 500 ms. One code step = 200 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_905DF6346925A8A3_H
#define FORK_FILTER_905DF6346925A8A3_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_905df6346925a8a3(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3728460 || pilot_uv != 3408550) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 25000) return -1;
    score -= (-INT64_C(7129)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 25000) return -1;
    score -= INT64_C(9255) * (int64_t)codes[1];
    return (score > (-INT64_C(33425383)) ? 1 : 0)
         | (score < (-INT64_C(33423350)) ? 2 : 0);
}
#endif

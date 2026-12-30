/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 1e5c0eb52004ecf9708b1b8721d0ae47001be175604b56341c9feb6f151aa34d
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_1E5C0EB52004ECF9_H
#define FORK_FILTER_1E5C0EB52004ECF9_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_1e5c0eb52004ecf9(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3920190 || pilot_uv != 3570040) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(1653)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(2443) * (int64_t)codes[1];
    return (score > (-INT64_C(2469287)) ? 1 : 0)
         | (score < (-INT64_C(2468406)) ? 2 : 0);
}
#endif

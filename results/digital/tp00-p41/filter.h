/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 61ef34260f6cf85896c4a48b4a290519e4cbd094977e01a452b6c7eeece88954
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_61EF34260F6CF858_H
#define FORK_FILTER_61EF34260F6CF858_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_61ef34260f6cf858(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3521930 || pilot_uv != 3398900) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(891)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1157) * (int64_t)codes[1];
    return (score > (-INT64_C(837859)) ? 1 : 0)
         | (score < (-INT64_C(837214)) ? 2 : 0);
}
#endif

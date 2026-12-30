/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 671abecd587c8ce976952339e7e458bf0fe8307927724c5eb896b38de4eba92e
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_671ABECD587C8CE9_H
#define FORK_FILTER_671ABECD587C8CE9_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_671abecd587c8ce9(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 3910540 || pilot_uv != 3725090) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(64) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(863)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(1121) * (int64_t)codes[2];
    return (score > (-INT64_C(1023431)) ? 1 : 0)
         | (score < (-INT64_C(1017652)) ? 2 : 0);
}
#endif

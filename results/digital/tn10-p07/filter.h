/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 668cb057f3ca760134e31e376eb511d7f6be97463058fc9698d96fa771c40aa3
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_668CB057F3CA7601_H
#define FORK_FILTER_668CB057F3CA7601_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_668cb057f3ca7601(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4075890 || pilot_uv != 3638880) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(21) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(203)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(288) * (int64_t)codes[2];
    return (score > (-INT64_C(335925)) ? 1 : 0)
         | (score < (-INT64_C(335831)) ? 2 : 0);
}
#endif

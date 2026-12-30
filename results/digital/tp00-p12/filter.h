/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 15e772d9a4f184e323c5bd48d3f54d243a03cd5b916b28e9170f0c3f0c8a68a2
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_15E772D9A4F184E3_H
#define FORK_FILTER_15E772D9A4F184E3_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_15e772d9a4f184e3(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4041790 || pilot_uv != 3784920) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(149) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(858)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(1041) * (int64_t)codes[2];
    return (score > (-INT64_C(1082298)) ? 1 : 0)
         | (score < (-INT64_C(1079016)) ? 2 : 0);
}
#endif

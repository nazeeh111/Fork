/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 8dac25804c8e3bfd4df08c6627dc6d5228806c11afc4e982f780672281ecb0a2
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_8DAC25804C8E3BFD_H
#define FORK_FILTER_8DAC25804C8E3BFD_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_8dac25804c8e3bfd(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 3844270 || pilot_uv != 3636300) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(7) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(102)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(147) * (int64_t)codes[2];
    return (score > (-INT64_C(164769)) ? 1 : 0)
         | (score < (-INT64_C(163642)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 27a78e26a65a2a071d5e173ff1569752e2b63da1fd321b2b4685dbef5e07fe85
 * Tick period 500 ms. One code step = 100 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_27A78E26A65A2A07_H
#define FORK_FILTER_27A78E26A65A2A07_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_27a78e26a65a2a07(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4075890 || pilot_uv != 3638880) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 50000) return -1;
    score -= INT64_C(5636) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 50000) return -1;
    score -= (-INT64_C(28121)) * (int64_t)codes[1];
    if (ticks[2] != 8u || codes[2] < 0 || codes[2] > 50000) return -1;
    score -= INT64_C(31779) * (int64_t)codes[2];
    return (score > (-INT64_C(300468662)) ? 1 : 0)
         | (score < (-INT64_C(300465627)) ? 2 : 0);
}
#endif

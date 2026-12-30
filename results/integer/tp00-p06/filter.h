/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 6310358a779b027951d5c33dbbb419080ca64b4327cac3574fd949c02c08eb43
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_6310358A779B0279_H
#define FORK_FILTER_6310358A779B0279_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_6310358a779b0279(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4084260 || pilot_uv != 3923890) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= INT64_C(11026) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= (-INT64_C(56577)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 10000) return -1;
    score -= INT64_C(63469) * (int64_t)codes[2];
    return (score > (-INT64_C(116684567)) ? 1 : 0)
         | (score < (-INT64_C(116681898)) ? 2 : 0);
}
#endif

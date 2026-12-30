/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 1fb81e95751f66d586558eea2eafa89d9b921c099e1b098955eb592232c326e9
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_1FB81E95751F66D5_H
#define FORK_FILTER_1FB81E95751F66D5_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_1fb81e95751f66d5(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4073320 || pilot_uv != 3828030) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(645) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(3432)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(4115) * (int64_t)codes[2];
    return (score > (-INT64_C(4344430)) ? 1 : 0)
         | (score < (-INT64_C(4340503)) ? 2 : 0);
}
#endif

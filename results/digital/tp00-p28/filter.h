/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract a6148e94c1dbbd9a8999d267462081f69beba804e8d7acfaf1f6ce291a559161
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_A6148E94C1DBBD9A_H
#define FORK_FILTER_A6148E94C1DBBD9A_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_a6148e94c1dbbd9a(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3734890 || pilot_uv != 3355150) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(169)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(343) * (int64_t)codes[1];
    return (score > (-INT64_C(568055)) ? 1 : 0)
         | (score < (-INT64_C(564420)) ? 2 : 0);
}
#endif

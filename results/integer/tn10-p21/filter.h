/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract d79d2f67a811c54df8567902a26d6f88ad36166ec51ae3aa2292d4a6d7db2371
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_D79D2F67A811C54D_H
#define FORK_FILTER_D79D2F67A811C54D_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_d79d2f67a811c54d(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3820470 || pilot_uv != 3648530) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(1743)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(2353) * (int64_t)codes[1];
    return (score > (-INT64_C(3422279)) ? 1 : 0)
         | (score < (-INT64_C(3419691)) ? 2 : 0);
}
#endif

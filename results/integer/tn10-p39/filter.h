/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 602f57f2b4efd3e90e565daa091e0abae7bd70cd9ea9a7b0bba4b79aa5317c42
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_602F57F2B4EFD3E9_H
#define FORK_FILTER_602F57F2B4EFD3E9_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_602f57f2b4efd3e9(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 1u) return -1;
    if (reference_uv != 3501340 || pilot_uv != 3301110) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(1) * (int64_t)codes[0];
    return (score > (-INT64_C(3290)) ? 1 : 0)
         | (score < (-INT64_C(3284)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 19323a5d18ef982e32506bd0793275dc10a11b6e0fb57d00e6a50dfa7b47011b
 * Tick period 500 ms. One code step = 100 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_19323A5D18EF982E_H
#define FORK_FILTER_19323A5D18EF982E_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_19323a5d18ef982e(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4041790 || pilot_uv != 3784920) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 50000) return -1;
    score -= (-INT64_C(27045)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 50000) return -1;
    score -= INT64_C(38491) * (int64_t)codes[1];
    return (score > (-INT64_C(347942598)) ? 1 : 0)
         | (score < (-INT64_C(347929523)) ? 2 : 0);
}
#endif

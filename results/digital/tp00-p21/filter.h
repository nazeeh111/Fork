/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 1683f958c4ebfa95523bb2283cbac82bf7d3c43cfc5a2fd67931377dc9149a8c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_1683F958C4EBFA95_H
#define FORK_FILTER_1683F958C4EBFA95_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_1683f958c4ebfa95(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3836550 || pilot_uv != 3733450) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(229)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(283) * (int64_t)codes[1];
    return (score > (-INT64_C(150975)) ? 1 : 0)
         | (score < (-INT64_C(150288)) ? 2 : 0);
}
#endif

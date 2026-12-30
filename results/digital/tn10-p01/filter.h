/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 59499831162c296cf555c5b446da29d02cdff70530efa0596f94196936d71c5e
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_59499831162C296C_H
#define FORK_FILTER_59499831162C296C_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_59499831162c296c(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4171760 || pilot_uv != 3878210) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(83) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(397)) * (int64_t)codes[1];
    if (ticks[2] != 10u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(544) * (int64_t)codes[2];
    return (score > (-INT64_C(750563)) ? 1 : 0)
         | (score < (-INT64_C(745338)) ? 2 : 0);
}
#endif

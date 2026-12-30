/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 601e6b0f16b3e050e13d0232ffbc6d10fa75bc44fb85f9d798758720d31c4436
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_601E6B0F16B3E050_H
#define FORK_FILTER_601E6B0F16B3E050_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_601e6b0f16b3e050(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3929840 || pilot_uv != 3820300) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(917)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1131) * (int64_t)codes[1];
    return (score > (-INT64_C(625465)) ? 1 : 0)
         | (score < (-INT64_C(620767)) ? 2 : 0);
}
#endif

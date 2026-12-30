/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 54168637dd6772ec9cece3d66a54d4cac0714c868e1f39abd4c397bebcc1c2a0
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_54168637DD6772EC_H
#define FORK_FILTER_54168637DD6772EC_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_54168637dd6772ec(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4073320 || pilot_uv != 3828030) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(55403)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(75669) * (int64_t)codes[1];
    return (score > (-INT64_C(125213660)) ? 1 : 0)
         | (score < (-INT64_C(125213275)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract cecc547ebf3a94b24274d032847ab4eb5c64c12a406351623775312ddc4e8bd8
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_CECC547EBF3A94B2_H
#define FORK_FILTER_CECC547EBF3A94B2_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_cecc547ebf3a94b2(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3844270 || pilot_uv != 3447150) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(439)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(585) * (int64_t)codes[1];
    return (score > (-INT64_C(461730)) ? 1 : 0)
         | (score < (-INT64_C(459771)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract a7ab28416520023fa933ba3193a26611f173ac10fc8e08d8efafb88821883cca
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_A7AB28416520023F_H
#define FORK_FILTER_A7AB28416520023F_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_a7ab28416520023f(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4029570 || pilot_uv != 3352580) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(7209)) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(9175) * (int64_t)codes[1];
    return (score > (-INT64_C(12382227)) ? 1 : 0)
         | (score < (-INT64_C(12381388)) ? 2 : 0);
}
#endif

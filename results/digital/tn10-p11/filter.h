/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract afa17dd91e257d0429027ac0462056f01812f503a0d9a2374f2825293381a785
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_AFA17DD91E257D04_H
#define FORK_FILTER_AFA17DD91E257D04_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_afa17dd91e257d04(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4031500 || pilot_uv != 3809370) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(6925)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(9459) * (int64_t)codes[1];
    return (score > (-INT64_C(7837129)) ? 1 : 0)
         | (score < (-INT64_C(7835329)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 669ef4c539a71d43c853647ec1515ccef163a1d543d3e59881d08bf8f1126b20
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_669EF4C539A71D43_H
#define FORK_FILTER_669EF4C539A71D43_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_669ef4c539a71d43(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 4171760 || pilot_uv != 3878210) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= INT64_C(2958) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= (-INT64_C(13729)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 10000) return -1;
    score -= INT64_C(16081) * (int64_t)codes[2];
    return (score > (-INT64_C(35066194)) ? 1 : 0)
         | (score < (-INT64_C(35055607)) ? 2 : 0);
}
#endif

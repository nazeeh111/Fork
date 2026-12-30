/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract d8e95a1e4a1298c3cd03df1c5c27aa54a59fedc2004017ee22544d6bdc90fcce
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_D8E95A1E4A1298C3_H
#define FORK_FILTER_D8E95A1E4A1298C3_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_d8e95a1e4a1298c3(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4164680 || pilot_uv != 3654320) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(381)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(643) * (int64_t)codes[1];
    return (score > (-INT64_C(820246)) ? 1 : 0)
         | (score < (-INT64_C(817618)) ? 2 : 0);
}
#endif

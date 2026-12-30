/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract c3a46c746883163d5a517483f16a1bca75d1c44080bbe8a9821537c0b41d1ad1
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_C3A46C746883163D_H
#define FORK_FILTER_C3A46C746883163D_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_c3a46c746883163d(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4005760 || pilot_uv != 3665900) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(393)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(631) * (int64_t)codes[1];
    return (score > (-INT64_C(737094)) ? 1 : 0)
         | (score < (-INT64_C(736266)) ? 2 : 0);
}
#endif

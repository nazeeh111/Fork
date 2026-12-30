/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 5936913a05e8577e3d0b95545c21a95c827bdc66859c6140b290b7b7edd86fcb
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_5936913A05E8577E_H
#define FORK_FILTER_5936913A05E8577E_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_5936913a05e8577e(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4029570 || pilot_uv != 3352580) return -1;
    int64_t score = 0;
    if (ticks[0] != 3u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(155)) * (int64_t)codes[0];
    if (ticks[1] != 6u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(357) * (int64_t)codes[1];
    return (score > (-INT64_C(658348)) ? 1 : 0)
         | (score < (-INT64_C(657527)) ? 2 : 0);
}
#endif

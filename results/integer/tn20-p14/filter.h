/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract cf3a15ff1ee01b859dff67add88c48ff678de3440d1cf125dbe21b2b7659697d
 * Tick period 500 ms. One code step = 200 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_CF3A15FF1EE01B85_H
#define FORK_FILTER_CF3A15FF1EE01B85_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_cf3a15ff1ee01b85(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3885450 || pilot_uv != 3353220) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 25000) return -1;
    score -= (-INT64_C(7209)) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 25000) return -1;
    score -= INT64_C(9175) * (int64_t)codes[1];
    return (score > (-INT64_C(30962265)) ? 1 : 0)
         | (score < (-INT64_C(30941184)) ? 2 : 0);
}
#endif

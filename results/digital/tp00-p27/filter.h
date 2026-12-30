/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 1e8e288236b8b11ed8339b6d95d8e4b5b67e33d3b3cb8291839348fbc6dede83
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_1E8E288236B8B11E_H
#define FORK_FILTER_1E8E288236B8B11E_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_1e8e288236b8b11e(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3736180 || pilot_uv != 3538510) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(433)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(591) * (int64_t)codes[1];
    return (score > (-INT64_C(498914)) ? 1 : 0)
         | (score < (-INT64_C(496669)) ? 2 : 0);
}
#endif

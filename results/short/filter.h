/* Fork grid score. Tick 500 ms. Step 1000 uV.
 * 1 excludes the pass margin, 2 excludes the failure margin.
 * -1 means invalid data. Never use as a zero-margin release gate. */
#ifndef FORK_SCORE_3F5202BD334611A4_H
#define FORK_SCORE_3F5202BD334611A4_H
#include <stdint.h>
#include <stddef.h>
static inline int fork_score_3f5202bd334611a4(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4029570 || pilot_uv != 3352580) return -1;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    const int64_t score = (-INT64_C(1)) * (int64_t)codes[0] + INT64_C(2) * (int64_t)codes[1];
    return score >= INT64_C(3256) ? 2 : 1;
}
#endif

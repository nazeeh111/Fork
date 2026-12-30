/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 4031c6b4a7a1511849c6ed476737b66f3bfe72306be4c1359e2c4a1c26184da8
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_4031C6B4A7A15118_H
#define FORK_FILTER_4031C6B4A7A15118_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_4031c6b4a7a15118(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 1u) return -1;
    if (reference_uv != 3640960 || pilot_uv != 3319120) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(1) * (int64_t)codes[0];
    return (score > (-INT64_C(3290)) ? 1 : 0)
         | (score < (-INT64_C(3285)) ? 2 : 0);
}
#endif

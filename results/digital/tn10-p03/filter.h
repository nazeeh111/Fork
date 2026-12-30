/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract a70c57ea2f3d2f61e28e969007a6b5418f386f7ae77e4a0fc30b4e3d66b8d550
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_A70C57EA2F3D2F61_H
#define FORK_FILTER_A70C57EA2F3D2F61_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_a70c57ea2f3d2f61(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 1u) return -1;
    if (reference_uv != 4153100 || pilot_uv != 3340350) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(1) * (int64_t)codes[0];
    return (score > (-INT64_C(3290)) ? 1 : 0)
         | (score < (-INT64_C(3286)) ? 2 : 0);
}
#endif

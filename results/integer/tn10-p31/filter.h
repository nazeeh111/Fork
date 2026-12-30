/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 02c3ebec287f29ac73a9f7f8ac95fe08b4635dffeb4715cd37feb39418b50759
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_02C3EBEC287F29AC_H
#define FORK_FILTER_02C3EBEC287F29AC_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_02c3ebec287f29ac(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3637740 || pilot_uv != 3469030) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(1763)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(2333) * (int64_t)codes[1];
    return (score > (-INT64_C(1793895)) ? 1 : 0)
         | (score < (-INT64_C(1789902)) ? 2 : 0);
}
#endif

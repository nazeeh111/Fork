/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 72e984cacb64561f3d7552ee45fd359ba93d34da64a73b7fcfb491baa89c982e
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_72E984CACB64561F_H
#define FORK_FILTER_72E984CACB64561F_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_72e984cacb64561f(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3875800 || pilot_uv != 3577760) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(1665)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(2431) * (int64_t)codes[1];
    return (score > (-INT64_C(2387369)) ? 1 : 0)
         | (score < (-INT64_C(2386929)) ? 2 : 0);
}
#endif

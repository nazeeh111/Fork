/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 8932281720d1ca0645fcfc9592d3191254a2475342851c847ea04489ad0c495c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_8932281720D1CA06_H
#define FORK_FILTER_8932281720D1CA06_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_8932281720d1ca06(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 3820470 || pilot_uv != 3648530) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= INT64_C(33) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= (-INT64_C(409)) * (int64_t)codes[1];
    if (ticks[2] != 9u || codes[2] < 0 || codes[2] > 5000) return -1;
    score -= INT64_C(582) * (int64_t)codes[2];
    return (score > (-INT64_C(651525)) ? 1 : 0)
         | (score < (-INT64_C(648554)) ? 2 : 0);
}
#endif

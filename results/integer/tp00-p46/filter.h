/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 6d32dd54e53614b899a82a5cb68268ce4529c61b4a49e44d3ef305df7f12fc2f
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_6D32DD54E53614B8_H
#define FORK_FILTER_6D32DD54E53614B8_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_6d32dd54e53614b8(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 1u) return -1;
    if (reference_uv != 3483330 || pilot_uv != 3344860) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= INT64_C(1) * (int64_t)codes[0];
    return (score > (-INT64_C(6580)) ? 1 : 0)
         | (score < (-INT64_C(6579)) ? 2 : 0);
}
#endif

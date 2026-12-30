/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract f98f9d3e96b09791893094b24c141078a5dd75bd12d2e423bec8efe995f43b49
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_F98F9D3E96B09791_H
#define FORK_FILTER_F98F9D3E96B09791_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_f98f9d3e96b09791(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4146670 || pilot_uv != 3561030) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(1641)) * (int64_t)codes[0];
    if (ticks[1] != 8u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(2455) * (int64_t)codes[1];
    return (score > (-INT64_C(2553540)) ? 1 : 0)
         | (score < (-INT64_C(2549143)) ? 2 : 0);
}
#endif

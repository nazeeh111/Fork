/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract dc51ba11c82b8f28fee869a9cb0f7c89bbb8ac94eb053704424f1a28d7be52b5
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_DC51BA11C82B8F28_H
#define FORK_FILTER_DC51BA11C82B8F28_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_dc51ba11c82b8f28(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4178840 || pilot_uv != 3777200) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(849)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1199) * (int64_t)codes[1];
    return (score > (-INT64_C(1095256)) ? 1 : 0)
         | (score < (-INT64_C(1095146)) ? 2 : 0);
}
#endif

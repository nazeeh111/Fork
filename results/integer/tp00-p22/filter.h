/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract cdd99bcfc9a5c2ca51e8cac98fd42b7dacdb24a4378359eff8e661132a68a9e7
 * Tick period 500 ms. One code step = 200 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_CDD99BCFC9A5C2CA_H
#define FORK_FILTER_CDD99BCFC9A5C2CA_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_cdd99bcfc9a5c2ca(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 3u) return -1;
    if (reference_uv != 3844270 || pilot_uv != 3636300) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 25000) return -1;
    score -= INT64_C(5636) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 25000) return -1;
    score -= (-INT64_C(28121)) * (int64_t)codes[1];
    if (ticks[2] != 8u || codes[2] < 0 || codes[2] > 25000) return -1;
    score -= INT64_C(31779) * (int64_t)codes[2];
    return (score > (-INT64_C(150228122)) ? 1 : 0)
         | (score < (-INT64_C(150224915)) ? 2 : 0);
}
#endif

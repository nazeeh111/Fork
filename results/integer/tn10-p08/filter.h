/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract c3ab697a91a444012f96d94185a6e251544ef48e0a919c3e9fa2f78bd0d64d06
 * Tick period 500 ms. One code step = 200 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_C3AB697A91A44401_H
#define FORK_FILTER_C3AB697A91A44401_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_c3ab697a91a44401(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4074610 || pilot_uv != 3353220) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 25000) return -1;
    score -= (-INT64_C(7209)) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 25000) return -1;
    score -= INT64_C(9175) * (int64_t)codes[1];
    return (score > (-INT64_C(30956440)) ? 1 : 0)
         | (score < (-INT64_C(30941184)) ? 2 : 0);
}
#endif

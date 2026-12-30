/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 73727f81a719e1621bef887a121e1506fb0e99363090f0cad3da333d7a0552ca
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_73727F81A719E162_H
#define FORK_FILTER_73727F81A719E162_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_73727f81a719e162(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4158890 || pilot_uv != 3947050) return -1;
    int64_t score = 0;
    if (ticks[0] != 5u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(211)) * (int64_t)codes[0];
    if (ticks[1] != 10u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(301) * (int64_t)codes[1];
    return (score > (-INT64_C(258628)) ? 1 : 0)
         | (score < (-INT64_C(257825)) ? 2 : 0);
}
#endif

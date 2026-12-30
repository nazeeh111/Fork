/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract a48ae92812cdc35eb7c6dfa536c623255c25214abe340d30f84163a4546086a0
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_A48AE92812CDC35E_H
#define FORK_FILTER_A48AE92812CDC35E_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_a48ae92812cdc35e(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3910540 || pilot_uv != 3725090) return -1;
    int64_t score = 0;
    if (ticks[0] != 4u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(6865)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(9519) * (int64_t)codes[1];
    return (score > (-INT64_C(15499473)) ? 1 : 0)
         | (score < (-INT64_C(15492709)) ? 2 : 0);
}
#endif

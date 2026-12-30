/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract d33b04f1a4988d24dcf49a0d07dbcfe445a729d1b3ce6de139b2c4f8b4171f4c
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_D33B04F1A4988D24_H
#define FORK_FILTER_D33B04F1A4988D24_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_d33b04f1a4988d24(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4085540 || pilot_uv != 3792000) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(6925)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(9459) * (int64_t)codes[1];
    return (score > (-INT64_C(7851506)) ? 1 : 0)
         | (score < (-INT64_C(7845029)) ? 2 : 0);
}
#endif

/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 8edd492ca5423b81fd11983d3902f82000ba49e7b3301131b02d63534a066fb4
 * Tick period 500 ms. One code step = 100 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_8EDD492CA5423B81_H
#define FORK_FILTER_8EDD492CA5423B81_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_8edd492ca5423b81(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 3734890 || pilot_uv != 3355150) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 50000) return -1;
    score -= (-INT64_C(7209)) * (int64_t)codes[0];
    if (ticks[1] != 5u || codes[1] < 0 || codes[1] > 50000) return -1;
    score -= INT64_C(9175) * (int64_t)codes[1];
    return (score > (-INT64_C(61881512)) ? 1 : 0)
         | (score < (-INT64_C(61874176)) ? 2 : 0);
}
#endif

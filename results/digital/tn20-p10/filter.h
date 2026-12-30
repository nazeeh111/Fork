/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 26cbafa675b695bb662b65ddb8da78a9c30040322583f76aa7eda4bc75662334
 * Tick period 500 ms. One code step = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_26CBAFA675B695BB_H
#define FORK_FILTER_26CBAFA675B695BB_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_26cbafa675b695bb(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4009620 || pilot_uv != 3418840) return -1;
    int64_t score = 0;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    score -= (-INT64_C(819)) * (int64_t)codes[0];
    if (ticks[1] != 7u || codes[1] < 0 || codes[1] > 5000) return -1;
    score -= INT64_C(1229) * (int64_t)codes[1];
    return (score > (-INT64_C(1280841)) ? 1 : 0)
         | (score < (-INT64_C(1276776)) ? 2 : 0);
}
#endif

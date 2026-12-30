/* Fork clock filter. Conditional margin exclusions only. No actuator access.
 * Contract 8137dbea904b462b93068b9e60f685498991da431469cd6250e7820fca4312a2
 * Tick period 500 ms. One code step = 500 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Three excludes both. Minus one means invalid data. No safety verdict. */
#ifndef FORK_FILTER_8137DBEA904B462B_H
#define FORK_FILTER_8137DBEA904B462B_H
#include <stdint.h>
#include <stddef.h>

static inline int fork_filter_8137dbea904b462b(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 2u) return -1;
    if (reference_uv != 4042440 || pilot_uv != 3907160) return -1;
    int64_t score = 0;
    if (ticks[0] != 6u || codes[0] < 0 || codes[0] > 10000) return -1;
    score -= (-INT64_C(3743)) * (int64_t)codes[0];
    if (ticks[1] != 9u || codes[1] < 0 || codes[1] > 10000) return -1;
    score -= INT64_C(4449) * (int64_t)codes[1];
    return (score > (-INT64_C(3868377)) ? 1 : 0)
         | (score < (-INT64_C(3865981)) ? 2 : 0);
}
#endif

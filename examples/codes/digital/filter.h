/* Fork code tree. One tick = 500 ms, one code = 1000 uV.
 * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.
 * Minus one means invalid input. No actuator access or safety verdict. */
#ifndef FORK_TREE_493DF20BA2B523AD_H
#define FORK_TREE_493DF20BA2B523AD_H
#include <stddef.h>
#include <stdint.h>
static inline int fork_tree_493df20ba2b523ad(int32_t reference_uv, int32_t pilot_uv,
    const uint32_t *ticks, const int32_t *codes, size_t n) {
    if (!ticks || !codes || n != 4u) return -1;
    if (reference_uv != 4029570 || pilot_uv != 3352580) return -1;
    if (ticks[0] != 2u || codes[0] < 0 || codes[0] > 5000) return -1;
    if (ticks[1] != 3u || codes[1] < 0 || codes[1] > 5000) return -1;
    if (ticks[2] != 4u || codes[2] < 0 || codes[2] > 5000) return -1;
    if (ticks[3] != 5u || codes[3] < 0 || codes[3] > 5000) return -1;
    if (codes[0] <= 3335) {
        if (codes[0] <= 3334) {
            if (codes[3] <= 3294) {
                int64_t score = 0;
                score -= (-INT64_C(1074713724)) * (int64_t)codes[0];
                score -= INT64_C(1367817467) * (int64_t)codes[3];
                return (score > (-INT64_C(923596665128)) ? 1 : 0)
                     | (score < (-INT64_C(923521044247)) ? 2 : 0);
            } else {
                int64_t score = 0;
                return (score > INT64_C(0) ? 1 : 0)
                     | (score < INT64_C(1) ? 2 : 0);
            }
        } else {
            if (codes[3] <= 3295) {
                int64_t score = 0;
                return (score > (-INT64_C(1)) ? 1 : 0)
                     | (score < INT64_C(0) ? 2 : 0);
            } else {
                int64_t score = 0;
                return (score > INT64_C(0) ? 1 : 0)
                     | (score < INT64_C(1) ? 2 : 0);
            }
        }
    } else {
        int64_t score = 0;
        score -= INT64_C(2789312669) * (int64_t)codes[3];
        return (score > (-INT64_C(9192892987512)) ? 1 : 0)
             | (score < (-INT64_C(9192808428471)) ? 2 : 0);
    }
}
#endif

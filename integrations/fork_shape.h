/* MIT. Exact scalar prefix bounds for an increasing concave response at zero.
 * C99, no heap or floating point. Pass an initialized, unmodified state to
 * fork_shape_push. Units can be ticks and microvolts. Bound includes the
 * target reporting error. A decision is conditional, never an interlock.
 * See docs/shape.md and research/shape.md for scope and the deque invariant.
 */
#ifndef FORK_SHAPE_H
#define FORK_SHAPE_H
#include <stdint.h>
#ifndef FORK_SHAPE_CAPACITY
#define FORK_SHAPE_CAPACITY 64
#endif
#if FORK_SHAPE_CAPACITY < 2 || FORK_SHAPE_CAPACITY > 65536
#error "Choose a hull capacity from 2 to 65536 inclusive"
#endif
#define FORK_SHAPE_MAX 10000000

typedef enum {
    FORK_SHAPE_EMPTY = 0,
    FORK_SHAPE_VERIFIED = 1,
    FORK_SHAPE_FALSIFIED = 2,
    FORK_SHAPE_AMBIGUOUS = 3,
    FORK_SHAPE_CONFLICT = 4,
    FORK_SHAPE_INVALID = 5,
    FORK_SHAPE_FULL = 6
} fork_shape_status;

typedef struct {
    int32_t t, lo;
} fork_shape_point;

typedef struct {
    fork_shape_status status;
    /* On codes 1..3 the closed interval is [lower, upper_num / upper_den].
     * The lower proof is a single reading at lower_at, the upper proof is
     * the chord from a lower observation at a to an upper observation at b.
     * On conflict the contradicting times are (a,b,c) or (a,b) if c==0.
     * Zero is the trusted origin. Other fields are undefined on errors. */
    int32_t lower, lower_at;
    int64_t upper_num;
    int32_t upper_den;
    int32_t a, b, c;
} fork_shape_result;

typedef struct {
    fork_shape_point hull[FORK_SHAPE_CAPACITY];
    uint32_t first, size;
    int32_t last, end, limit, error;
    int32_t rise, run, high_at, peak, peak_at;
    fork_shape_result out;
} fork_shape;

static inline fork_shape_status fork_shape_init(fork_shape *s, int32_t horizon,
                                               int32_t limit, int32_t target_error) {
    if (!s) return FORK_SHAPE_INVALID;
    *s = (fork_shape){0};
    if (horizon <= 0 || horizon > FORK_SHAPE_MAX ||
        limit < -FORK_SHAPE_MAX || limit > FORK_SHAPE_MAX ||
        target_error < 0 || target_error > FORK_SHAPE_MAX)
        return s->out.status = FORK_SHAPE_INVALID;
    s->end = horizon;
    s->limit = limit;
    s->error = target_error;
    s->size = 1; /* known (0,0) */
    return s->out.status;
}

static inline fork_shape_point fork_shape_get_(const fork_shape *s, uint32_t i) {
    return s->hull[(s->first + i) % FORK_SHAPE_CAPACITY];
}

static inline int64_t fork_shape_value_(const fork_shape *s, int32_t t) {
    fork_shape_point p = fork_shape_get_(s,0);
    return (int64_t)p.lo * s->run + (int64_t)(t - p.t) * s->rise;
}

static inline fork_shape_status fork_shape_push(fork_shape *s, int32_t t,
                                              int32_t value, int32_t radius) {
    if (!s) return FORK_SHAPE_INVALID;
    if (s->out.status >= FORK_SHAPE_CONFLICT) return s->out.status;
    if (t <= s->last || t > s->end || value < -FORK_SHAPE_MAX ||
        value > FORK_SHAPE_MAX || radius < 0 || radius > FORK_SHAPE_MAX)
        return s->out.status = FORK_SHAPE_INVALID;
    fork_shape_result *r = &s->out;
    const int32_t lo = value - radius, hi = value + radius;
    const int64_t ceiling = fork_shape_value_(s,t);
    if (hi < s->peak) {
        r->a = s->peak_at; r->b = t; r->c = 0;
        return r->status = FORK_SHAPE_CONFLICT;
    }
    if (s->run && (int64_t)lo*s->run > ceiling) {
        r->a = fork_shape_get_(s,0).t; r->b = s->high_at; r->c = t;
        return r->status = FORK_SHAPE_CONFLICT;
    }
    if (!s->run || (int64_t)hi*s->run < ceiling) {
        /* The largest possible last slope decreases. Walk the lower
         * contacts in increasing time to the tangent ending at (t,hi). */
        while (s->size > 1) {
            fork_shape_point p = fork_shape_get_(s,0), q = fork_shape_get_(s,1);
            if ((int64_t)(hi - p.lo)*(q.t - p.t) >=
                (int64_t)(q.lo - p.lo)*(t - p.t)) break;
            s->first = (s->first + 1u) % FORK_SHAPE_CAPACITY;
            --s->size;
        }
        fork_shape_point a = fork_shape_get_(s,0);
        s->rise = hi - a.lo;
        s->run = t - a.t;
        s->high_at = t;
    }
    if (lo > s->peak) {
        /* Pop contacts dominated by the new lower point. Never remove
         * the front here. Equal consecutive slopes need one segment. */
        while (s->size > 1) {
            fork_shape_point p = fork_shape_get_(s,s->size-2u);
            fork_shape_point q = fork_shape_get_(s,s->size-1u);
            if ((int64_t)(q.lo - p.lo)*(t - q.t) >
                (int64_t)(lo - q.lo)*(q.t - p.t)) break;
            --s->size;
        }
        if (s->size >= FORK_SHAPE_CAPACITY) return r->status = FORK_SHAPE_FULL;
        s->hull[(s->first+s->size)%FORK_SHAPE_CAPACITY] = (fork_shape_point){t,lo};
        ++s->size;
        s->peak = lo;
        s->peak_at = t;
    }
    s->last = t;
    r->lower_at = s->peak_at;
    r->lower = s->peak - s->error;
    r->upper_num = fork_shape_value_(s,s->end) + (int64_t)s->error*s->run;
    r->upper_den = s->run;
    r->a = fork_shape_get_(s,0).t;
    r->b = s->high_at;
    if (r->lower > s->limit) return r->status = FORK_SHAPE_FALSIFIED;
    if (r->upper_num <= (int64_t)s->limit*r->upper_den)
        return r->status = FORK_SHAPE_VERIFIED;
    return r->status = FORK_SHAPE_AMBIGUOUS;
}
#endif

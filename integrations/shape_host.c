/* Host-side independent test harness. Only accepts generated test vectors. */
#include "fork_shape.h"
#include <inttypes.h>
#include <stdio.h>

static int boundary_tests(void) {
    fork_shape s;
    if (fork_shape_init(NULL,1,0,0) != FORK_SHAPE_INVALID) return 1;
    if (fork_shape_push(NULL,1,0,0) != FORK_SHAPE_INVALID) return 2;
    if (fork_shape_init(&s,0,0,0) != FORK_SHAPE_INVALID) return 3;
    if (fork_shape_init(&s,10,0,-1) != FORK_SHAPE_INVALID) return 4;
    if (fork_shape_init(&s,10,INT32_MIN,0) != FORK_SHAPE_INVALID) return 5;
    if (fork_shape_init(&s,10,0,0) != FORK_SHAPE_EMPTY) return 6;
    if (fork_shape_push(&s,0,4,0) != FORK_SHAPE_INVALID) return 7;
    if (fork_shape_push(&s,1,1,1) != FORK_SHAPE_INVALID) return 8;
    fork_shape_init(&s,10,0,0);
    if (fork_shape_push(&s,1,INT32_MAX,0) != FORK_SHAPE_INVALID) return 9;
    fork_shape_init(&s,10,0,0);
    if (fork_shape_push(&s,1,0,-2) != FORK_SHAPE_INVALID) return 10;
    fork_shape_init(&s,10,0,0);
    if (fork_shape_push(&s,11,0,0) != FORK_SHAPE_INVALID) return 11;
    fork_shape_init(&s,1000,0,0);
    if (fork_shape_push(&s,1,0,0) != FORK_SHAPE_VERIFIED) return 12;
    if (fork_shape_push(&s,2,2,0) != FORK_SHAPE_CONFLICT) return 13;
    if (fork_shape_push(&s,3,3,0) != FORK_SHAPE_CONFLICT) return 14;
    fork_shape_init(&s,1000,0,0);
    /* Strictly falling positive slopes and very loose upper bounds. */
    for (int32_t j=1;j<=FORK_SHAPE_CAPACITY;++j) {
        const int32_t low = 2000*j-j*j;
        fork_shape_status x = fork_shape_push(&s,j,low+1000000,1000000);
        if (x != (j==FORK_SHAPE_CAPACITY ? FORK_SHAPE_FULL : FORK_SHAPE_FALSIFIED))
            return 15;
    }
    return 0;
}

int main(void) {
    int err = boundary_tests();
    if (err) return 20+err;
    fork_shape s;
    int32_t count,end,limit,error,t,x,r;
    while (scanf("%" SCNd32, &count)==1) {
        if (count<1 || count>100000 || scanf("%" SCNd32 "%" SCNd32 "%" SCNd32,
                     &end,&limit,&error)!=3) return 2;
        if (fork_shape_init(&s,end,limit,error) != FORK_SHAPE_EMPTY) return 3;
        for (int32_t j=0;j<count;++j) {
            if (scanf("%" SCNd32 "%" SCNd32 "%" SCNd32,&t,&x,&r)!=3) return 4;
            fork_shape_status st = fork_shape_push(&s,t,x,r);
            if (st == FORK_SHAPE_FULL || st == FORK_SHAPE_INVALID) return 5;
            fork_shape_result z = s.out;
            printf("%d %" PRId32 " %" PRId64 " %" PRId32 " %" PRId32 " %" PRId32
                   " %" PRId32 " %" PRId32 "\n",(int)st,z.lower,z.upper_num,
                   z.upper_den,z.lower_at,z.a,z.b,z.c);
        }
    }
    return feof(stdin) ? 0 : 6;
}

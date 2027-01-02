// SPDX-License-Identifier: MIT
#include <mmio.h>
#include <stdio.h>
#include <string.h>

typedef int compare(const void *, const void *, size_t);
extern compare words, four, pico2_memcmp, picos_memcmp;

static int empty(const void *a, const void *b, size_t n)
{
    return 0;
}

static int rt(const void *a, const void *b, size_t n)
{
    const unsigned char *p = a, *q = b;

    for (; n; n--, p++, q++) {
        if (*p != *q)
            return *p - *q;
    }
    return 0;
}

struct input {
    const char *id;
    unsigned n, a1, a2, k, b1, b2;
    int sign;
};
struct method {
    const char *name;
    compare *fn;
};
#include CASE_HEADER

static unsigned char x[4096 + 32 + 64] __attribute__((aligned(32)));
static unsigned char y[4096 + 32 + 64] __attribute__((aligned(32)));

int main(void)
{
    for (unsigned i = 0; i < sizeof(inputs) / sizeof(*inputs); ++i) {
        const struct input *c = inputs + i;
        unsigned n = c->n, k = c->k;
        unsigned char *a = x + c->a1, *b = y + c->a2;
        unsigned end = n + 64 + (c->a1 > c->a2 ? c->a1 : c->a2);
        memset(x, 0x55, end);
        memset(y, 0xaa, end);
        for (unsigned j = 0; j < n; ++j)
            a[j] = b[j] = 'a' + j % 23;
        if (k < n) {
            a[k] = c->b1;
            b[k] = c->b2;
            if (k + 1 < n) {
                a[k + 1] = c->b2;
                b[k + 1] = c->b1;
            }
        }
        for (unsigned j = 0; j < sizeof(methods) / sizeof(*methods); ++j) {
            compare *volatile fn = methods[j].fn;
            int sum = 0;
            printf("case %s %s %s\n", CASE_SET, c->id, methods[j].name);
            bench_mark_start();
            for (int call = 0; call < CALLS; ++call) {
                int r = fn(a, b, n);
                sum += (r > 0) - (r < 0);
            }
            bench_mark_stop();
            printf("result %d %d\n", sum, CALLS);
            if (sum != (methods[j].fn == empty ? 0 : c->sign * CALLS))
                return 1;
        }
    }
    return 0;
}

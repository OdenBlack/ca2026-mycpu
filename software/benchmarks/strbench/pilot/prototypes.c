#include <stddef.h>
#include <stdint.h>
#define F __attribute__((noipa))
typedef unsigned word __attribute__((may_alias));
F int words(const void *aa, const void *bb, size_t n)
{
    const unsigned char *a = aa, *b = bb;
    if (!(((uintptr_t) a | (uintptr_t) b) & 3))
        while (n >= 4 && *(const word *) a == *(const word *) b) {
            a += 4;
            b += 4;
            n -= 4;
        }
    for (; n; n--, a++, b++)
        if (*a != *b)
            return *a - *b;
    return 0;
}
F int four(const void *aa, const void *bb, size_t n)
{
    const unsigned char *a = aa, *b = bb;
    if (!(((uintptr_t) a | (uintptr_t) b) & 3)) {
        while (n >= 16) {
            const word *p = (const word *) a, *q = (const word *) b;
            if (p[0] != q[0] || p[1] != q[1] || p[2] != q[2] || p[3] != q[3])
                break;
            a += 16;
            b += 16;
            n -= 16;
        }
        while (n >= 4 && *(const word *) a == *(const word *) b) {
            a += 4;
            b += 4;
            n -= 4;
        }
    }
    for (; n; n--, a++, b++)
        if (*a != *b)
            return *a - *b;
    return 0;
}

// SPDX-License-Identifier: MIT
// quiz-arith: write the routines of Problem C of the quiz here, in RV32I
// assembly. The contracts are in quiz-arith.h; the checks in main.c say what each
// routine must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_mulu
    .type quiz_mulu, @function
quiz_mulu:                      # a0 = a * b modulo 2^32, a = a0, b = a1
    li      t0, 0
mulu_loop:
    andi    t1, a1, 1
    beq     t1, x0, mulu_skip
    add     t0, t0, a0

mulu_skip:
    slli    a0, a0, 1
    srli    a1, a1, 1
    bne     a1, x0, mulu_loop
    mv      a0, t0
    ret
    .size quiz_mulu, .-quiz_mulu

    .globl quiz_qmul15
    .type quiz_qmul15, @function
quiz_qmul15:                    # a0 = a * b in Q15, rounded, a tie away from zero
    addi    sp, sp, -16
    sw      ra, 0(sp)
    jal     ra, quiz_mulu
    srai    t0, a0, 31

    li      t1, 16384
    add     t1, t0, t1
    add     a0, a0, t1
    srai    a0, a0, 15
    lw      ra, 0(sp)
    addi    sp, sp, 16
    ret
    .size quiz_qmul15, .-quiz_qmul15

    .globl quiz_udivmod
    .type quiz_udivmod, @function
quiz_udivmod:                   # a0 = n / d, a1 = n % d (unsigned, d != 0)
    li      t0, 0
    li      t1, 0
    li      t2, 32

div_loop:
    srli    t3, a0, 31
    slli    a0, a0, 1
    slli    t1, t1, 1
    add     t1, t1, t3
    slli    t0, t0, 1
    bltu    t1, a1, div_skip
    sub     t1, t1, a1
    addi    t0, t0, 1

div_skip:
    addi    t2, t2, -1
    bne     t2, x0, div_loop
    mv      a0, t0
    mv      a1, t1
    ret
    .size quiz_udivmod, .-quiz_udivmod

    .globl quiz_isqrt
    .type quiz_isqrt, @function
quiz_isqrt:                     # a0 = floor(sqrt(x)), a1 = x - a0 * a0
    li      t0, 0
    li      t1, 0
    li      t2, 16

sqrt_loop:
    srli    t3, a0, 30
    slli    a0, a0, 2
    slli    t1, t1, 2
    add     t1, t1, t3
    slli    t4, t0, 2
    addi    t4, t4, 1
    slli    t0, t0, 1
    bltu    t1, t4, sqrt_skip
    sub     t1, t1, t4
    addi    t0, t0, 1

sqrt_skip:
    addi    t2, t2, -1
    bne     t2, x0, sqrt_loop
    mv      a0, t0
    mv      a1, t1
    ret
    .size quiz_isqrt, .-quiz_isqrt

    .globl quiz_smin
    .type quiz_smin, @function
quiz_smin:                      # a0 = the smaller of a0 and a1 (signed)
    slt     t0, a0, a1
    sub     t1, x0, t0
    xor     a0, a0, a1
    and     a0, a0, t1
    xor     a0, a0, a1
    ret
    .size quiz_smin, .-quiz_smin

    .globl quiz_clz5
    .type quiz_clz5, @function
quiz_clz5:                      # a0 = the leading zeros of a0 (a0 != 0)
    li      t0, 0
    srli    t1, a0, 16
    bne     t1, x0, clz_8
    addi    t0, t0, 16
    slli    a0, a0, 16

clz_8:
    srli    t1, a0, 24
    bne     t1, x0, clz_4
    addi    t0, t0, 8
    slli    a0, a0, 8

clz_4:
    srli    t1, a0, 28
    bne     t1, x0, clz_2
    addi    t0, t0, 4
    slli    a0, a0, 4

clz_2:
    srli    t1, a0, 30
    bne     t1, x0, clz_1
    addi    t0, t0, 2
    slli    a0, a0, 2

clz_1:
    srli    t1, a0, 31
    xori    t1, t1, 1
    add     a0, t0, t1
    ret
    .size quiz_clz5, .-quiz_clz5

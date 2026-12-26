// SPDX-License-Identifier: MIT
// quiz-nn: write the routines of Problem E of the quiz here, in RV32I assembly.
// The contracts are in quiz-nn.h; the checks in main.c say what each routine
// must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// quiz_states (the array of states) is defined by main.c: use
// lui/addi with %hi(quiz_states) and %lo(quiz_states). The tables of the network
// come in through the pointer in a1 of quiz_net.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_rank
    .type quiz_rank, @function
quiz_rank:                      # a0 = p * 1197 + o, p = a0, o = a1
    slli    t0, a0, 7
    slli    t1, a0, 2
    add     t1, t0, t1
    add     t1, t1, a0
    slli    t2, t1, 3
    add     t2, t1, t2
    add     a0, t2, a1
    ret
    .size quiz_rank, .-quiz_rank

    .globl quiz_slot
    .type quiz_slot, @function
quiz_slot:                      # a0 = quiz_states + 130 * i, i = a0
    slli    t0, a0, 7
    slli    t1, a0, 1
    add     t2, t0, t1
    lui     t3, %hi(quiz_states)
    addi    t3, t3, %lo(quiz_states)
    add     a0, t3, t2
    ret
    .size quiz_slot, .-quiz_slot

    .globl quiz_state_copy
    .type quiz_state_copy, @function
quiz_state_copy:                # element dst = element src, dst = a0, src = a1 (even)
    slli    t0, a0, 7
    slli    t2, a0, 1
    add     t0, t0, t2
    slli    t1, a1, 7
    slli    t2, a1, 1
    add     t1, t1, t2
    lui     t2, %hi(quiz_states)
    addi    t2, t2, %lo(quiz_states)
    add     t0, t2, t0
    add     t1, t2, t1

    li      t2, 32
copy_loop:
    lw      t3, 0(t1)
    sw      t3, 0(t0)
    addi    t1, t1, 4
    addi    t0, t0, 4
    addi    t2, t2, -1
    bne     t2, x0, copy_loop

    lhu     t3, 0(t1)
    sh      t3, 0(t0)
    ret
    .size quiz_state_copy, .-quiz_state_copy

    .globl quiz_mul16
    .type quiz_mul16, @function
quiz_mul16:                     # a0 = a * b, a = a0, b = a1 from -4096 to 4096
    bge     a1, x0, mul_start
    sub     a0, x0, a0
    sub     a1, x0, a1

mul_start:
    li      t0, 0

mul_loop:
    andi    t1, a1, 1
    beq     t1, x0, skip_add
    add     t0, a0, t0

skip_add:
    slli    a0, a0, 1
    srli    a1, a1, 1
    bne     a1, x0, mul_loop
    mv      a0, t0
    ret
    .size quiz_mul16, .-quiz_mul16

    .globl quiz_net
    .type quiz_net, @function
quiz_net:                       # a0 = the sine of u in Q4.12, u = a0, tables at a1
    addi    sp, sp, -32
    sw      ra, 0(sp)
    sw      s0, 4(sp)
    sw      s1, 8(sp)
    sw      s2, 12(sp)
    sw      s3, 16(sp)
    sw      s4, 20(sp)
    sw      s5, 24(sp)

    mv      s0, a0
    mv      s1, a1
    lh      s2, 48(s1)
    slli    s2, s2, 12
    li      s3, 0

net_loop:
    slli    s4, s3, 1
    add     s4, s1, s4
    lh      a0, 0(s4)
    mv      a1, s0
    jal     ra, quiz_mul16
    srai    a0, a0, 12
    lh      t0, 16(s4)
    add     a0, a0, t0

    li      t0, 16384
    add     a0, t0, a0
    blt     a0, x0, clamp_low
    li      t0, 32767
    blt     t0, a0, clamp_high
    j       clamp_done

clamp_low:
    li      a0, 0
    j       clamp_done

clamp_high:
    mv      a0, t0
    j       clamp_done

clamp_done:
    srli    t0, a0, 10
    andi    t1, a0, 1023
    slli    t0, t0, 1
    add     t2, s1, t0
    addi    t2, t2, 50
    lh      s5, 0(t2)
    lh      t3, 2(t2)

    sub     a0, t3, s5
    mv      a1, t1
    jal     ra, quiz_mul16
    srai    a0, a0, 10
    add     a0, a0, s5
    mv      a1, a0
    lh      a0, 32(s4)
    jal     ra, quiz_mul16

    add     s2, a0, s2
    addi    s3, s3, 1
    li      t0, 8
    blt     s3, t0, net_loop
    srai    a0, s2, 12

    lw      ra, 0(sp)
    lw      s0, 4(sp)
    lw      s1, 8(sp)
    lw      s2, 12(sp)
    lw      s3, 16(sp)
    lw      s4, 20(sp)
    lw      s5, 24(sp)
    addi    sp, sp, 32
    ret
    .size quiz_net, .-quiz_net

    .globl quiz_dfs
    .type quiz_dfs, @function
quiz_dfs:                       # a0 = sum over m = n..0 of (x ^ m), n = a0, x = a1
    addi    sp, sp, -16
    sw      ra, 0(sp)
    sw      a0, 4(sp)
    sw      a1, 8(sp)
    beq     a0, x0, dfs_base

    addi    a0, a0, -1
    jal     ra, quiz_dfs
    lw      t0, 4(sp)
    lw      t1, 8(sp)
    xor     t2, t0, t1
    add     a0, a0, t2
    j       dfs_end

dfs_base:
    mv      a0, a1

dfs_end:
    lw      ra, 0(sp)
    addi    sp, sp, 16
    ret
    .size quiz_dfs, .-quiz_dfs

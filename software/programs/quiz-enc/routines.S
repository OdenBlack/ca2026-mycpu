// SPDX-License-Identifier: MIT
// quiz-enc: write the instruction builders of Problem A of the quiz here, in RV32I
// assembly. The contracts are in quiz-enc.h; the checks in main.c say what each
// routine must return, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); the arguments are in a0, a1, ... and the word comes back in a0; s0 to
// s11 and sp must come back as they were; a routine may call another one of this file.
// Every routine below returns zero, so every check fails until you replace it.

    .text

    .globl quiz_mk_i
    .type quiz_mk_i, @function
quiz_mk_i:                      # a0 = opcode, a1 = funct3, a2 = rd, a3 = rs1, a4 = imm (12 bits)
    slli    t0, a1, 12
    slli    t1, a2, 7
    slli    t2, a3, 15
    slli    t3, a4, 20
    or      a0, a0, t0
    or      a0, a0, t1
    or      a0, a0, t2
    or      a0, a0, t3
    ret
    .size quiz_mk_i, .-quiz_mk_i

    .globl quiz_mk_s
    .type quiz_mk_s, @function
quiz_mk_s:                      # a0 = funct3, a1 = rs1, a2 = rs2, a3 = imm (-2048 to 2047)
    slli    t0, a0, 12
    slli    t1, a1, 15
    slli    t2, a2, 20
    andi    t3, a3, 0x1F
    slli    t3, t3, 7
    srli    t4, a3, 5
    slli    t4, t4, 25

    li      a0, 0x23
    or      a0, a0, t0
    or      a0, a0, t1
    or      a0, a0, t2
    or      a0, a0, t3
    or      a0, a0, t4
    ret
    .size quiz_mk_s, .-quiz_mk_s

    .globl quiz_mk_b
    .type quiz_mk_b, @function
quiz_mk_b:                      # a0 = funct3, a1 = rs1, a2 = rs2, a3 = off (even, -4096 to 4094)
    slli    t0, a0, 12
    slli    t1, a1, 15
    slli    t2, a2, 20

    srli    t3, a3, 12
    andi    t3, t3, 0x01
    slli    t3, t3, 31

    srli    t4, a3, 5
    andi    t4, t4, 0x3F
    slli    t4, t4, 25

    srli    t5, a3, 1
    andi    t5, t5, 0x0F
    slli    t5, t5, 8

    srli    t6, a3, 11
    andi    t6, t6, 0x01
    slli    t6, t6, 7

    li      a0, 0x63
    or      a0, a0, t0
    or      a0, a0, t1
    or      a0, a0, t2
    or      a0, a0, t3
    or      a0, a0, t4
    or      a0, a0, t5
    or      a0, a0, t6
    ret
    .size quiz_mk_b, .-quiz_mk_b

    .globl quiz_mk_j
    .type quiz_mk_j, @function
quiz_mk_j:                      # a0 = rd, a1 = off (even, -1048576 to 1048574)
    slli    t0, a0, 7

    srli    t1, a1, 20
    andi    t1, t1, 0x01
    slli    t1, t1, 31

    srli    t2, a1, 1
    andi    t2, t2, 0x3FF
    slli    t2, t2, 21

    srli    t3, a1, 11
    andi    t3, t3, 0x01
    slli    t3, t3, 20

    srli    t4, a1, 12
    andi    t4, t4, 0xFF
    slli    t4, t4, 12

    li      a0, 0x6F
    or      a0, a0, t0
    or      a0, a0, t1
    or      a0, a0, t2
    or      a0, a0, t3
    or      a0, a0, t4
    ret
    .size quiz_mk_j, .-quiz_mk_j

    .globl quiz_mk_u
    .type quiz_mk_u, @function
quiz_mk_u:                      # a0 = opcode (lui 0x37, auipc 0x17), a1 = rd, a2 = imm20
    slli    t0, a1, 7
    slli    t1, a2, 12
    or      t1, t1, t0
    or      a0, t1, a0
    ret
    .size quiz_mk_u, .-quiz_mk_u

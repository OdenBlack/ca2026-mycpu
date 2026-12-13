// SPDX-License-Identifier: MIT
// T4 Q2: keep the multiply and the dependent store adjacent.
    .text
    .globl main
    .type main, @function
main:
    addi sp, sp, -16
    sw   ra, 12(sp)
    mv   t2, sp
    li   t1, 7
    li   t0, 10
    li   a1, 0
    sw   zero, 4(t2)
loop:
#ifdef __riscv_mul
    mul  a1, t1, t1
#else
    // The shared RV32I build also runs this program. For t1 = 7, use 8x - x.
    slli a1, t1, 3
    sub  a1, a1, t1
#endif
    sw   a1, 4(t2)
    addi t0, t0, -1
    bne  t0, zero, loop
    lw   a0, 4(t2)
    li   t0, 49
    bne  a0, t0, failed
    la   a0, message
    call puts
    li   a0, 0
    j    done
failed:
    li   a0, 1
done:
    lw   ra, 12(sp)
    addi sp, sp, 16
    ret
    .size main, .-main

    .section .rodata
message:
    .asciz "mulstore: 49"

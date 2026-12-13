// SPDX-License-Identifier: MIT
// T4 Q3: measure serialization around a cycle counter read.
    .option push
    .option arch, +zicsr
    .text
    .globl main
    .type main, @function
main:
    addi sp, sp, -16
    sw   ra, 12(sp)
    // Track Other in the waveform without reading a CSR inside the loop.
    csrwi mhpmevent10, 8
    li   t1, 0
    li   t0, 10
loop:
    csrr a1, mcycle
    add  t1, t1, a1
    addi t0, t0, -1
    bne  t0, zero, loop

    // A stopped counter would yield ten copies of the last sample.
    slli t2, a1, 3
    slli t3, a1, 1
    add  t2, t2, t3
    beq  t1, t2, failed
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
    .option pop

    .section .rodata
message:
    .asciz "csrloop: ok"

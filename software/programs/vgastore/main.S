// SPDX-License-Identifier: MIT
// T5 Q3. Measure from the first sw in MEM through the last bne commit.
// Configure the counters before both loops and sample them in the trace.
// Use the default event IDs from mmio.h unless supplied by the build.
#ifndef HPM_EVENT_DIVIDER_BUSY
#define HPM_EVENT_DIVIDER_BUSY 1
#define HPM_EVENT_TAKEN_BRANCH 2
#define HPM_EVENT_TRAP_TAKEN 3
#define HPM_EVENT_LOAD_USE_STALL 4
#define HPM_EVENT_FLUSH_BUBBLE 5
#define HPM_EVENT_INSTRUCTION_WAIT 6
#define HPM_EVENT_DATA_WAIT 7
#define HPM_EVENT_OTHER 8
#endif

    .option push
    .option arch, +zicsr
    .equ PALETTE0, 0x20000040
    .equ RED, 0x00ff0000
    .equ COUNT, 100
    .text
    .globl main
    .type main, @function
main:
    addi sp, sp, -16
    sw   ra, 12(sp)
    csrwi mhpmevent3,  HPM_EVENT_DIVIDER_BUSY
    csrwi mhpmevent4,  HPM_EVENT_TAKEN_BRANCH
    csrwi mhpmevent5,  HPM_EVENT_TRAP_TAKEN
    csrwi mhpmevent6,  HPM_EVENT_LOAD_USE_STALL
    csrwi mhpmevent7,  HPM_EVENT_FLUSH_BUBBLE
    csrwi mhpmevent8,  HPM_EVENT_INSTRUCTION_WAIT
    csrwi mhpmevent9,  HPM_EVENT_DATA_WAIT
    csrwi mhpmevent10, HPM_EVENT_OTHER

    la   t0, ram_word
    li   t1, RED
    li   t2, COUNT
ram_loop:
    sw   t1, 0(t0)
    addi t2, t2, -1
    bne  t2, zero, ram_loop

    li   t0, PALETTE0
    li   t2, COUNT
vga_loop:
    sw   t1, 0(t0)
    addi t2, t2, -1
    bne  t2, zero, vga_loop

    // Check both locations outside the measured windows.
    lw   t3, 0(t0)
    bne  t3, t1, failed
    la   t0, ram_word
    lw   t3, 0(t0)
    bne  t3, t1, failed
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

    .section .bss
    .balign 4
ram_word:
    .zero 4

    .section .rodata
message:
    .asciz "vgastore: ok"

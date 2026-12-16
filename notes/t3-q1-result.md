# T3 Q1 — Measurement and comparison

[T3 Q1 prediction before measurement](https://github.com/OdenBlack/ca2026-mycpu/blob/a804f85a2fa73ee16436e74a90a719ce66c776e5/notes/t3-q1.md)

I adapted `irqtrap` into [irqdiv](https://github.com/OdenBlack/ca2026-mycpu/blob/fd3e496337d834c075f27168e650dfc735a18122/software/programs/irqdiv/main.c) and registered it as `irqdiv privileged T3` in the [manifest](https://github.com/OdenBlack/ca2026-mycpu/blob/fd3e496337d834c075f27168e650dfc735a18122/software/programs/MANIFEST). I set `PERIOD=1000` ticks and used `x = x / divisor` with a volatile unsigned divisor of 7 to force a real `DIVU` on each iteration. I matched retirement records to disassembly to identify instructions at timer interrupts.

Run these commands from the project root.

```bash
cd ~/computer-architecture/ca2026-mycpu
export BOOTCAMP_DIR="$HOME/chisel-bootcamp"
export PATH="$PWD/build/t3-test-k_l90f23:$HOME/.local/bin:$HOME/riscv/toolchain/bin:$PATH"
deps="$PWD/build/t1-q1-div8-dioNbM/deps/usr"
export CPATH="$deps/include" LIBRARY_PATH="$deps/lib/x86_64-linux-gnu"
out=$(mktemp -d "$PWD/build/t3-q1-XXXXXXXX")
make -C software irqdiv ARCH=rv32im_zicsr
make -C 3-csr-trap sim ELF="$PWD/build/sw/mycpu/rv32im_zicsr/irqdiv.elf" \
  SIM_ARGS="+retire-log=$out/irqdiv.log +trace=$out/irqdiv.fst"
cp build/sw/mycpu/rv32im_zicsr/irqdiv.dis "$out/"
echo "$out"
```

Measured output follows.

```text
checksum: 47dbf187
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 6 of 8 ticks landed in the checksum
cycles=142675 instret=37550
```

C0 is the first post-reset cycle. Each PC record consumes one cycle and `idle N` advances N cycles. Here `mtime` increments every cycle without intervening writes, so the low 32 bits read at `0x0200bff8` match the cycle number. C55 read 55. C65 wrote the low half of `mtimecmp` with `0x41f`, giving the first expiry at C1055. The handler reread time at C1094, scheduling the next expiry at C2094, a 1,039-cycle interval.

| No. | `mtime` expiry | Interrupt accepted | Deferred PC | Lost division cycles | `mret` retires | Resumed instruction retires |
|---:|---:|---:|---|---:|---:|---:|
| 1 | 1055 | 1055 | `0x80000248` | 22 | 1123 | 1158 |
| 2 | 2094 | 2094 | `0x80000248` | 25 | 2162 | 2197 |
| 3 | 3133 | 3133 | `0x80000248` | 25 | 3201 | 3236 |
| 4 | 4172 | 4172 | `0x80000248` | 25 | 4240 | 4275 |
| 5 | 5211 | 5211 | `0x80000248` | 25 | 5279 | 5314 |
| 6 | 6250 | 6250 | `0x80000248` | 25 | 6309 | 6344 |
| 7 | 138125 | 138127 | `0x800002e8` | 0 | 138192 | 138193 |
| 8 | 139163 | 139165 | `0x800002e8` | 0 | 139221 | 139222 |

The first six interrupted `0x80000248: divu a5,a5,a4`. The last two occurred before `0x800002e8: csrc mstatus,a3`. Because interrupt records have a 0 in the `inst` field, I looked up the PC in the disassembly and checked what actually retired after `mret`.

These excerpts show interrupts 1, 2 and 7. Leading cycle numbers are accumulated from the trace. Other fields are original.

```text
1055  pc=80000248 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
2094  pc=80000248 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
138127  pc=800002e8 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
```

`mip=00000080` indicates MTIP (bit 7) is set. In `trap=80000007:00000000`, the top bit of `mcause` is 1 and cause 7 indicates a machine timer interrupt. `mtval` is 0. `next=80000044` points to `trap_vector`.

**Restarting division (Exercise 3.9)**

Before the first interrupt, `add` retired in cycle 1032. Nothing retired for 22 cycles (1033–1054). Cycle 1055 accepted the interrupt and canceled division, counting separately as trap entry. In cycle 1123, `mret` returned to `0x80000248`. `DIVU` restarted in cycles 1124–1158, taking 35 cycles including 34 waiting cycles and a final write of `a5 = 0x1fc5df9d`. Interrupts 2–6 each lost 25 cycles and required another 35 after return. I predicted at least one interrupted division and observed six.

The trace below shows the interruption and the return in two excerpts. The handler body runs between them.

```text
pc=80000240 inst=fff40413 next=80000244 rd=8 val=00000ba2 mem=- csr=- trap=- halt=0 mip=-
pc=80000244 inst=010787b3 next=80000248 rd=15 val=de691d4b mem=- csr=- trap=- halt=0 mip=-
idle 22
pc=80000248 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
pc=80000044 inst=fc010113 next=80000048 rd=2 val=803fffb0 mem=- csr=- trap=- halt=0 mip=00000080
```

```text
pc=800000d0 inst=30200073 next=80000248 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 34
pc=80000248 inst=02e7d7b3 next=8000024c rd=15 val=1fc5df9d mem=- csr=- trap=- halt=0 mip=-
pc=8000024c inst=0097d713 next=80000250 rd=14 val=000fe2ef mem=- csr=- trap=- halt=0 mip=-
```

**WFI wakeup (Exercise 3.10)**

Before `WFI` the program disabled global interrupts but kept the timer individually enabled. The first `WFI` waited 985 cycles (137140–138124). On the seventh expiry in cycle 138125, `irq.wake` was 1 and `WFI` retired. With `mstatus.MIE` still 0, `irq.valid` was 0. In cycle 138126 `csrs` enabled MIE and in cycle 138127 the CPU accepted the interrupt. The second `WFI` waited 965 cycles, retired at 139163 and led to acceptance at 139165. Both MIE-enabling instructions retired normally without widening the cycle gap. Trace excerpts follow.

```text
idle 985
pc=800002e0 inst=10500073 next=800002e4 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=800002e4 inst=3006a073 next=800002e8 rd=0 val=00000000 mem=- csr=300:00001888 trap=- halt=0 mip=00000080
pc=800002e8 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
```

| Cycle | Event | Change in `cycles` | Change in `instret` |
|---:|---|---:|---:|
| 138125 | Timer expires, WFI wakes and retires | 1 | 1 |
| 138126 | CSRS sets mstatus.MIE, effective next cycle | 1 | 1 |
| 138127 | CPU accepts interrupt before CSRC | 1 | 0 |

WFI records `mip=-` from the saved `wfi_mip` at wait entry. The following CSRS already sees `mip=00000080`. Although acceptance follows wakeup by two cycles, WFI and CSRS both retire, so these three cycles contribute just one trap to the gap.

Pure wait cycles equal the difference between WFI retirement and the preceding retirement minus the WFI retirement cycle.

| WFI | Previous retirement | Wait interval (inclusive) | WFI retirement | Wait cycles |
|---|---:|---|---:|---:|
| First | 137139 | 137140–138124 | 138125 | 138125 − 137139 − 1 = 985 |
| Second | 138197 | 138198–139162 | 139163 | 139163 − 138197 − 1 = 965 |

Subtracting loop division, canceled operations, WFI and traps leaves `105125 − 102000 − 147 − 1950 − 8 = 1020` cycles. Ordinary division or remainder would account for 1020 ÷ 34 = 30 operations. In the trace, the formatting routine retired `0x80000c78` (`REMU`) and `0x80000c90` (`DIVU`) 15 times each, every time preceded by `idle 34`, exactly explaining the remainder.

| Source | Calculation | `cycles` − `instret` |
|---|---|---:|
| Retired loop `DIVU` | 3000 × 34 | 102000 |
| Canceled divisions | 22 + 5 × 25 | 147 |
| Two WFI waits | 985 + 965 | 1950 |
| Formatting `REMU` and `DIVU` | `0x80000c78` and `0x80000c90`, 15 each, totaling 30 × 34 | 1020 |
| Timer traps | 8 × 1 | 8 |
| Other stalls | No other idle periods found | 0 |
| Total | 142675 − 37550 | 105125 |

Each trap generates a record without increasing `instret`. Normal handler instructions increment both `cycles` and `instret`, so handler duration needs no separate term. Substituting the measurements into the predicted formula gives an error of 0 cycles.

# T3 Q2 — Measurement and comparison

[T3 Q2 prediction before measurement](https://github.com/OdenBlack/ca2026-mycpu/blob/7c37d1223efca685012f21e93e85afd02c3d3114/notes/t3-q2.md)

Changing `TICK_DIVISOR` from 1 to 61 made the original `irqtrap` take **735,940 cycles**, 429 above the predicted 735,511 (about 0.058%). The standalone `perf` produced identical output line by line.

This experiment uses `irqtrap` with `PERIOD=1500`. At divisor 61, `mtime` increments every 61 CPU cycles. Starting at a tick boundary, 1,500 ticks take 91,500 cycles. The program accepts six timer interrupts and waits for two more using WFI. The default model accepted interrupt eight at cycle 32,017, leaving 35,528 − 32,017 = 3,511 cycles until exit. Reusing that tail gives 8 × 91,500 + 3,511 = 735,511 cycles.

The table compares both runs.

| Metric | Divisor 1 | Divisor 61 |
|---|---:|---:|
| irqtrap total `cycles` | 35,528 | 735,940 |
| irqtrap total `instret` | 31,550 | 552,032 |
| Interrupts during checksum | 6/8 | 0/8 |
| First WFI wait cycles | 1,485 | 91,453 |
| Second WFI wait cycles | 1,465 | 91,427 |
| perf total `cycles` / `instret` | 17,028 / 12,846 | 17,028 / 12,846 |

With divisor 61, `irqtrap` printed the following output. The simulator supplied the last line.

```text
checksum: 88080046
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 0 of 8 ticks landed in the checksum
cycles=735940 instret=552032
```

The first four lines match. Interrupt timing changed, but the initial checksum value and 3,000 iterations remained identical. The program still waits for six interrupts before using WFI twice. Line five originally read `perf: 6 of 8 ticks landed in the checksum`. With divisor 61 the program cleared `computing` by cycle 27,082, before the first interrupt at 91,500, reducing the count to 0. All six initial interrupts arrived during polling of `ticks`, whose repeated instructions increased `instret`.

The trace explains the 429-cycle discrepancy in two parts.

| Event | Cycle at divisor 61 | Observation |
|---|---:|---|
| First interrupt accepted | 91,500 | Tick 1,500 |
| Sixth interrupt accepted | 549,000 | `mtime` = 9,000 |
| Main reads `mtime` to schedule first WFI | 549,459 | `mtime` = 9,007 |
| First WFI retires / seventh interrupt accepted | 640,927 / 640,929 | Trap two cycles after expiry |
| Second WFI retires / eighth interrupt accepted | 732,427 / 732,429 | Trap two cycles after expiry |

After interrupt six, main exits polling and prints `ticks: 6` before rereading `mtime`. The reading is 7 ticks later, making the next threshold 9,007 + 1,500 = 10,507. Expiry seven occurs at 10,507 × 61 = 640,927. Expiry eight occurs at 732,427, later than eight full intervals by 7 × 61 = **427 cycles**.

The last WFI retires on expiry. The following `csrs` enables global interrupts and the CPU takes the trap one cycle later. Since the predicted tail starts at acceptance, include these **2 cycles**. The measured tail remains 735,940 − 732,429 = 3,511 cycles. The full calculation follows.

```text
732,000 + 427 + 2 + 3,511 = 735,940 cycles
```

Combined WFI waiting grew from 2,950 to 182,880 cycles, up **179,930 cycles**, just 70 below the predicted 180,000. The change in `cycles − instret` is also 179,930 cycles, given by (735,940 − 552,032) − (35,528 − 31,550). These waits are already in the totals.

All 14 output lines of standalone `perf` matched. Both runs gave `work` equal to `50cc2483`, with `mcycle=3552` and `minstret=1410` in the measured interval. The divider was busy for 2,142 cycles, 128 branches or jumps were taken and events 3–8 were zero. Identical instructions without traps preserved the gap of 3,552 − 1,410 = 2,142 cycles. The full 17,028 cycles include startup and output.

All 16 `cosim-programs` programs passed at the specified divisor. During replay the reference model reads pending requests from `mip` and decides acceptance using its own CSRs. The trace reflects the later timer requests. For `irqtrap`, 552,040 records matched, exactly 552,032 retired instructions plus 8 interrupts.

```text
PASS irqtrap: 552040 records in 735940 cycles (183900 without a record) agree with the golden model, exit 0
PASS perf: 12846 records in 17028 cycles (4182 without a record) agree with the golden model, exit 0
```

#### Reproducing the timer comparison

Use the environment from Q1 and run from the repository root. Each simulation uses the same divisor as its model build.

```bash
out=$(mktemp -d "$PWD/build/t3-timer-XXXXXXXX")
for p in irqtrap perf; do
  make -C software "$p" ARCH=rv32im_zicsr
done
for tick in 1 61; do
  make -C 3-csr-trap verilator TICK_DIVISOR="$tick"
  for p in irqtrap perf; do
    make -C 3-csr-trap sim TICK_DIVISOR="$tick" \
      ELF="$PWD/build/sw/mycpu/rv32im_zicsr/$p.elf" \
      SIM_ARGS="+retire-log=$out/$p-$tick.retire" > "$out/$p-$tick.txt" 2>&1
  done
done
make -C 3-csr-trap cosim-programs TICK_DIVISOR=61
```

The following program output and simulator totals are identical for both `perf` runs.

```text
work: 50cc2483
perf: mcycle 3552
perf: minstret 1410
perf: event 1 (divider busy) 2142
perf: event 2 (taken branch or jump) 128
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: yes
cycles=17028 instret=12846
```

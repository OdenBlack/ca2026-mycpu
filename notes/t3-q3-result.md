# T3 Q3 — Measurement and comparison

[Prediction before measurement](https://github.com/OdenBlack/ca2026-mycpu/blob/617eccb86fc142fc23362941deadd7f3d9527695/notes/t3-q3.md).

I used [perfwork](https://github.com/OdenBlack/ca2026-mycpu/blob/fd3e496337d834c075f27168e650dfc735a18122/software/programs/perfwork/main.c) for the baseline and [perfworknop](https://github.com/OdenBlack/ca2026-mycpu/blob/fd3e496337d834c075f27168e650dfc735a18122/software/programs/perfworknop/main.c) for the delayed freeze.

Baseline `perfwork` retired 20 instructions in 156 measured cycles. The comparison build `perfworknop` inserted one `nop` before freezing, yielding 157 cycles and 21 instructions. All eight HPM event counts matched predictions in both builds.

The custom `work()` starts at `acc = 1000`. Each iteration reads `volatile uint32_t divisor` (value 3) once and updates `acc` by unsigned division. The four quotients are 333, 111, 37 and 12. Both builds print `work: 0000000c`. Following `perf`, I froze counters using `mcountinhibit`, assigned events 1–8 to `mhpmcounter3` through `mhpmcounter10` in order and cleared them. I unfroze them for the function, then froze them again to read results.

Baseline disassembly shows the compiler inlined `work()` into `main()`. The measured loop body follows.

```asm
800000fc: lw    a4,32(a3)        # divisor
80000100: addi  a5,a5,-1
80000104: divu  a1,a1,a4
80000108: bnez  a5,800000fc
```

`bnez` executes four times with `a5` equal to 3, 2, 1 and 0. The first three branches go back and the fourth falls through. With no additional calls or returns, I predicted **3 occurrences** of event 2. The measurement was `perf: event 2 (taken branch or jump) 3`. The inherited summary `taken branches counted: no` checks `c[3] > 64`, so a count of 3 prints `no`.

The table reports counter values and cycle attribution.

| Counter | Baseline | With nop |
|---|---:|---:|
| `mcycle` | 156 | 157 |
| `minstret` | 20 | 21 |
| event 1 · divider busy | 136 | 136 |
| event 2 · taken branch or jump | 3 | 3 |
| event 3 · trap taken | 0 | 0 |
| event 4 · load-use stall | 0 | 0 |
| Event 5 · Flush bubbles | 0 | 0 |
| event 6 · I-side wait | 0 | 0 |
| event 7 · D-side wait | 0 | 0 |
| event 8 · other | 0 | 0 |

The baseline retires 20 instructions comprising `li` and `lui` before the loop (2), four iterations (4 × 4), then `li` and the freezing `csrw` (2). Four ordinary divisions wait 34 cycles each for **136 cycles**. The two values of `mcycle − minstret` are `156 − 20 = 136` and `157 − 21 = 136`, both equal to the sum of events 1, 4, 5, 6, 7 and 8. Event 2 separately counts retired taken transfers.

Inserting `nop` delays the freeze by one instruction. The table compares both runs.

| PC | Baseline | With nop |
|---|---|---|
| `0x8000010c` | `li a5,2045` | `nop` |
| `0x80000110` | `csrw mcountinhibit,a5` | `li a5,2045` |
| `0x80000114` | `csrr a5,mcycle` | `csrw mcountinhibit,a5` |

The freezing `csrw` moved from `0x80000110` to `0x80000114`. Freezing takes effect after it retires. The added `nop` retires sequentially in one cycle, increasing `mcycle` and `minstret` by 1 without triggering any of the eight events. Full simulator totals including startup and printing were 12,290 `cycles` and 10,998 `instret` for the baseline versus 12,291 `cycles` and 10,999 `instret` for the comparison. All eight HPM counts matched predictions in both builds.

#### Reproducing the counter experiment

Build and inspect both binaries before running the simulations. Use the Q1 environment and the default timer.

```bash
out=$(mktemp -d "$PWD/build/t3-counters-XXXXXXXX")
for p in perfwork perfworknop; do
  make -C software "$p" ARCH=rv32im_zicsr
  grep -A6 '800000fc:' "$PWD/build/sw/mycpu/rv32im_zicsr/$p.dis"
done
for p in perfwork perfworknop; do
  make -C 3-csr-trap sim TICK_DIVISOR=1 \
    ELF="$PWD/build/sw/mycpu/rv32im_zicsr/$p.elf" \
    SIM_ARGS="+retire-log=$out/$p.retire"
done
```

**perfwork**

```text
work: 0000000c
perf: mcycle 156
perf: minstret 20
perf: event 1 (divider busy) 136
perf: event 2 (taken branch or jump) 3
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: no
cycles=12290 instret=10998
```

**perfworknop**

```text
work: 0000000c
perf: mcycle 157
perf: minstret 21
perf: event 1 (divider busy) 136
perf: event 2 (taken branch or jump) 3
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: no
cycles=12291 instret=10999
```

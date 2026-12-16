# T4 Q3 — Measurement and comparison

Measured CPI for Stall, Forward and EarlyBranch was **2.45, 1.95 and 2.20**, respectively, matching predictions. EarlyBranch saved 9 flush cycles versus Forward but incurred 9 additional serialization cycles. The remaining difference comes from one `addi → bne` data stall each iteration. [English prediction (dc598ca)](https://github.com/OdenBlack/ca2026-mycpu/blob/dc598ca/notes/t4-q3.md)

#### Test program and scoring interval

All three pipelines ran the same `rv32im_zicsr` ELF with zero waits. The program `software/programs/csrloop/main.S` sets `t0` to 10 and clears `t1` to 0. Each iteration reads the low 32 bits of `mcycle` and immediately uses `add` to accumulate the value into `t1`.

```asm
loop:
    csrr a1, mcycle      # 0x80000058
    add  t1, t1, a1      # 0x8000005c
    addi t0, t0, -1      # 0x80000060
    bne  t0, zero, loop  # 0x80000064
```

Scoring includes retirement of the first `csrr` through the tenth `bne`, totaling 40 instructions and 9 taken branches. Waiting before the first `csrr` retirement and checks after the loop are excluded. Before the loop the program configures `mhpmevent10 = 8` so `mhpmcounter10` counts Other events. Reading the counter delta from the waveform verifies serialization cost without inserting additional CSR instructions.

#### Predictions and measurements

| Within scoring interval | Stall | Forward | EarlyBranch |
|---|---:|---:|---:|
| Retired instructions | 40 | 40 | 40 |
| Serialization waits (`hpm8`) | 20 | 20 | 29 |
| Data stalls (`hpm4`) | 20 | 0 | 10 |
| Branch flushes (`hpm5`) | 18 | 18 | 9 |
| Predicted cycles | 98 | 78 | 88 |
| Measured cycles | 98 | 78 | 88 |
| Predicted CPI | 2.45 | 1.95 | 2.20 |
| Measured CPI | 2.45 | 1.95 | 2.20 |

In all three traces, each `csrr` and following `add` are separated by `idle 2`. While `csrr` occupies EX or MEM, `behind_serial` blocks younger instructions in ID until `csrr` commits, even if they never read `a1`. With valid ID, `id_bubble` selects the load-use event only when `hazard.io.stall && !serial_wait && !behind_serial` is asserted, assigning `LoadUseStall` in that case. These ten serialization waits therefore contribute **20 cycles** to `hpm8`.

All three pipelines' `hpm4` counts follow from `addi → bne`. Stall waits 2 cycles per iteration for WB to write `t0`. Forward receives the operand in EX. EarlyBranch compares in ID, waiting 1 cycle for `addi` to reach MEM.

#### Why does EarlyBranch add 9 cycles to hpm8?

The excerpt covers EarlyBranch's first iteration and the start of the second. All variants show `idle 2` after a taken branch. The waveform distinguishes the two events.

```text
pc=80000058    csrr    a1 = 44
idle 2
pc=8000005c    add
pc=80000060    addi
idle 1
pc=80000064    bne
idle 2
pc=80000058    csrr    a1 = 53
```

| EarlyBranch FST tick | Retiring instruction | Waveform observation |
|---|---|---|
| 3796 | First `bne` | Next iteration's `csrr` is in ID while `bne` remains in MEM, with `serial_wait = 1`. |
| 3798 | None | `mem_bubble = 5`, a branch flush bubble reaches MEM. |
| 3800 | None | `mem_bubble = 8`, the bubble from waiting in ID for commit reaches MEM. |
| 3802 | Second `csrr` | `hpm_counters_7` rose from 6 to 7, confirming one cycle counted as Other. |

Stall and Forward resolve branches in EX. Both cycles count toward `hpm5`. By the time the next `csrr` reaches ID, the previous `bne` is in WB and EX and MEM are empty. EarlyBranch resolves in ID, losing just 1 flush cycle per taken branch. The next `csrr` also arrives earlier and waits 1 cycle for `bne` to commit. EarlyBranch therefore totals `10 × 2 + 9 × 1 = 29` cycles of Other.

#### Reproducing csrloop

I built [csrloop/main.S](https://github.com/OdenBlack/ca2026-mycpu/blob/8b0f8577462d1c2a6281f1f1a87199cfe2aec73f/software/programs/csrloop/main.S) once and used the same ELF on all three pipelines. Run from the repository root with the course Bootcamp and toolchain configured.

```bash
mkdir -p build
out=$(mktemp -d "$PWD/build/t4-csrloop-XXXXXXXX")
make -C software csrloop ARCH=rv32im_zicsr
for v in Stall Forward EarlyBranch; do
  make -C 4-pipeline sim VARIANT="$v" ARCH=rv32im_zicsr I_WAIT=0 D_WAIT=0 \
    ELF="$PWD/build/sw/mycpu/rv32im_zicsr/csrloop.elf" \
    SIM_ARGS="+retire-log=$out/$v.log +trace=$out/$v.fst"
done
```

**EarlyBranch retirement trace, first iteration through the next loop entry**

```text
pc=80000058 inst=b00025f3 next=8000005c rd=11 val=0000002c mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=8000005c inst=00b30333 next=80000060 rd=6 val=0000002c mem=- csr=- trap=- halt=0 mip=-
pc=80000060 inst=fff28293 next=80000064 rd=5 val=00000009 mem=- csr=- trap=- halt=0 mip=-
idle 1
pc=80000064 inst=fe029ae3 next=80000058 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000058 inst=b00025f3 next=8000005c rd=11 val=00000035 mem=- csr=- trap=- halt=0 mip=-
```

For Exercise 4.4, the first `csrr` retires at relative C0. Serialization costs C1–C2 before `add` retires at C3. The decrement retires at C4, C5 is a data wait, and the branch retires at C6. The flush at C7 and the serialization wait at C8 precede the next `csrr` at C9.

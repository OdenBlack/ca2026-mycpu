# T4 Q2 — Measurement and comparison

All three retired 40 loop instructions. Stall took 98 cycles, Forward 58 and EarlyBranch 59, matching predictions. In each of the first nine iterations, EarlyBranch saved one flush cycle, offsetting one data wait in ID. The final untaken branch incurred only the data wait, costing one more cycle than Forward. [English prediction (8213e65)](https://github.com/OdenBlack/ca2026-mycpu/blob/8213e65/notes/t4-q2.md)

#### Experiment and scoring interval

The assigned sequence was `multiply-store (data)`. I built `software/programs/mulstore/main.S` for `rv32im_zicsr` and ran the same ELF on all three pipelines with zero instruction and data waits. I set `t0 = 10` and `t1 = 7` and pointed `t2` at reserved stack space. Disassembly confirmed four consecutive loop instructions.

```asm
loop:
    mul  a1, t1, t1      # 0x80000060
    sw   a1, 4(t2)       # 0x80000064
    addi t0, t0, -1      # 0x80000068
    bne  t0, zero, loop  # 0x8000006c
```

The RAW dependencies are `mul → sw` on store data `a1` and `addi → bne` on branch operand `t0`. In all three traces each `sw` wrote `0x00000031` (49) to `0x803ffff4`. Scoring includes the first `mul` retirement through the tenth `bne` retirement. Loop cycles equal 40 retired instructions plus all `idle` cycles within that interval. Setup, result checking and output are excluded.

#### Checking predictions against retirement traces

`idle N` denotes N cycles without retirement between adjacent records. Each dependency occurs 10 times, while the loop branches back only 9 times.

| Trace position | Stall | Forward | EarlyBranch |
|---|---:|---:|---:|
| `mul → sw` (10 times) | 10 × 2 = 20 | 0 | 0 |
| `addi → bne` (10 times) | 10 × 2 = 20 | 0 | 10 × 1 = 10 |
| `bne → mul` (9 taken branches) | 9 × 2 = 18 | 9 × 2 = 18 | 9 × 1 = 9 |
| Predicted cycles | 98 | 58 | 59 |
| Measured cycles | 40 + 40 + 18 = 98 | 40 + 0 + 18 = 58 | 40 + 10 + 9 = 59 |
| Measured CPI (cycles ÷ 40) | 2.45 | 1.45 | 1.475 |

In EarlyBranch the first iteration's two `idle 1` entries bracket the branch. This excerpt shows PCs and waits with instruction names added on the right.

```text
pc=80000060    mul
pc=80000064    sw
pc=80000068    addi
idle 1         Wait for updated t0
pc=8000006c    bne
idle 1         Taken branch, refetch
pc=80000060    mul
```

The tenth `bne` must still wait for `t0 = 0` to evaluate the condition. All three traces show this `bne` followed immediately at `0x80000070` by `lw` without any `idle`.

#### Waveform analysis

**Figure 2 — Measured waveforms from the first `mul` entering ID to the next iteration's `mul` entering ID across all three pipelines**

![image](https://hackmd.io/_uploads/rJDhVFoeQl.png)

Each column samples the low clock phase. Adjacent columns are 2 FST ticks apart, equivalent to 1 CPU cycle. Yellow marks instructions held in ID by dependencies. `-` marks a bubble. Each row uses its own pipeline's FST time base.

- **Stall** At ticks 3810 and 3812, `sw` stays in ID while `mul` moves through EX and MEM. At 3814, `mul` reaches WB, `decode_stall` falls to 0 and `sw` leaves ID. Similarly, `bne` waits at 3818 and 3820 and resumes at 3822. The branch is taken in EX at 3824. The next `mul` enters ID at 3828.
- **Forward** At tick 3788, `sw` is in EX and `mul` in MEM, so EX/MEM forwards the product. `addi → bne` also forwards in time. At 3792 both `decode_stall` and `fetch_flush` are 1. ID contains a wrong-path instruction, so this cycle already counts toward the branch penalty and cannot count again as a data stall.
- **EarlyBranch** At tick 3782, `bne` needs `t0` in ID while `addi` is in EX. At 3784, `addi` reaches MEM and EX/MEM supplies `t0 = 9` to ID. Thus `decode_stall` falls to 0 as the taken branch raises `fetch_flush` to 1. ID has a bubble at 3786 and receives the next `mul` at 3788.

`fetch_flush` cancels wrong-path fetches. All three pipelines assert it for only one cycle per transfer. The retirement gap between `bne` and the next `mul` reveals the actual loss. Stall and Forward resolve in EX and lose two cycles. EarlyBranch resolves in ID and loses one.

#### Reproducing mulstore

I built [mulstore/main.S](https://github.com/OdenBlack/ca2026-mycpu/blob/93f7df109ad73387e91404498e398e52e7eb86bb/software/programs/mulstore/main.S) once and used the same ELF on all three pipelines. Run from the repository root with the course Bootcamp and toolchain configured.

```bash
mkdir -p build
out=$(mktemp -d "$PWD/build/t4-mulstore-XXXXXXXX")
make -C software mulstore ARCH=rv32im_zicsr
for v in Stall Forward EarlyBranch; do
  make -C 4-pipeline sim VARIANT="$v" ARCH=rv32im_zicsr I_WAIT=0 D_WAIT=0 \
    ELF="$PWD/build/sw/mycpu/rv32im_zicsr/mulstore.elf" \
    SIM_ARGS="+retire-log=$out/$v.log +trace=$out/$v.fst"
done
```

**Stall retirement trace, first iteration through the next loop entry**

```text
pc=80000060 inst=026305b3 next=80000064 rd=11 val=00000031 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000064 inst=00b3a223 next=80000068 rd=0 val=00000000 mem=w:803ffff4:4:00000031 csr=- trap=- halt=0 mip=-
pc=80000068 inst=fff28293 next=8000006c rd=5 val=00000009 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=8000006c inst=fe029ae3 next=80000060 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000060 inst=026305b3 next=80000064 rd=11 val=00000031 mem=- csr=- trap=- halt=0 mip=-
```

For Exercise 4.2, take the first `mul` retirement as C0. C1–C2 are empty while the store waits for its data. The store retires at C3 and `addi` at C4. C5–C6 are the branch operand wait, and `bne` retires at C7. The taken branch costs C8–C9, so the next `mul` retires at C10. The last branch falls through and saves those last two cycles.

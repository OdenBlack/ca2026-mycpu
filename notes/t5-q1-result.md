# T5 Q1 - Dhrystone bus cost

EarlyBranch took **441,090 cycles**, 20,504 fewer than predicted. Forward took
**481,599 cycles**, exactly as predicted. Both variants incurred the expected
instruction and data waits. The difference came from fewer flush bubbles and
serialization stalls in EarlyBranch.

## Prediction and measurement

The [original prediction](t5-q1.md) was pushed in `aafbc66` before measurement.
The benchmark used 500 Dhrystone iterations, `rv32im_zicsr`, synchronous RAM
and `RAM_WAIT=0`. EarlyBranch was the assigned variant and Forward the comparison.
All counts below use the HPM interval (243,041 retired instructions). The
program's shorter `instret` interval covers 243,020 instructions.

| Counter | EarlyBranch predicted | EarlyBranch measured | Forward predicted | Forward measured |
|---|---:|---:|---:|---:|
| `hpm_cycles` | 461,594 | 441,090 | 481,599 | 481,599 |
| `hpm_instret` | 243,041 | 243,041 | 243,041 | 243,041 |
| `hpm1` divider | 0 | 0 | 0 | 0 |
| `hpm2` taken branches and jumps | 43,509 | 43,509 | 43,509 | 43,509 |
| `hpm4` data hazards | 35,000 | 35,000 | 11,500 | 11,500 |
| `hpm5` flush bubbles | 43,509 | 23,009 | 87,018 | 87,018 |
| `hpm6` instruction waits | 43,509 | 43,509 | 43,509 | 43,509 |
| `hpm7` data waits | 96,503 | 96,503 | 96,503 | 96,503 |
| `hpm8` other stalls | 32 | 28 | 28 | 28 |

The EarlyBranch T4 and T5 traces match instruction by instruction (PC and
instruction word) within the HPM interval. The T5 trace contains 58,000 RAM
loads and 38,503 RAM stores. Each load waits for R after AR, and each store
waits for B after AW and W. The 96,503 MEM stall cycles match `hpm7`.
The extra fetch cycle after each of the 43,509 redirects accounts for `hpm6`.
`hpm2` counts events and is excluded from the stall sum.

## EarlyBranch - 20,500 fewer flush bubbles

In 20,500 of the 43,509 cycles with `pipe.fetch.flush` asserted, the following
cycle had both `pipe.memory.stall` and `pipe.execute.stall` asserted. The
example below shows a `ret` at `0x80000448` following a `sw` at `0x80000444`.
A dash denotes an empty stage.

| T5 cycle | ID | EX | MEM | Fetch flush | MEM stall |
|---:|---|---|---|---:|---:|
| 19418 | ret | sw | 0x80000440 | 1 | 0 |
| 19419 | - | ret | sw | 0 | 1 |
| 19420 | - | ret | sw | 0 | 0 |
| 19421 | 0x8000083c | - | ret | 1 | 0 |

The return redirects in ID at cycle 19418. At 19419 the store is waiting for
its response, so EX holds the return. The flush bubble cannot enter EX.
At 19420 the store completes and ID is still empty. By then `fetch.io.gap`
indicates an instruction wait. That bubble enters EX at 19421 and reaches
MEM at 19422. The pipeline counts a bubble when it reaches MEM, so the lost
flush bubble never increments `hpm5`. This leaves 43,509 - 20,500 = 23,009
flush bubbles.

## EarlyBranch - four fewer other stalls

The measured interval includes two calls each to `read_cycle()` and
`read_instret()`. The first instructions are `rdcycleh` at `0x80000044`
and `rdinstreth` at `0x80000058`. Both require serialization.

For the call at `0x8000080c`, the T4 redirect occurs at cycle 13872.
At 13874, `rdcycleh` is in ID while `jal` is still in MEM. It stays in ID
through 13875. On T5 the redirect occurs at 19367. The extra fetch cycle
delays `rdcycleh` until 19370, when EX and MEM are empty. It enters EX at
19371 without a separate serialization stall. The same overlap occurs on
all four calls, reducing `hpm8` from 32 to 28.

## Forward and cycle totals

Forward resolves a redirect in EX only when the instruction can advance.
A stalled older memory access delays the redirect itself. Once the redirect
fires, the branch or jump enters MEM and no older store can hold it in EX.
The two flush bubbles per redirect therefore remain in the count. Resolving
the jump in EX also gives it time to leave MEM before the target CSR reaches
ID even on T4. Forward already had 28 other stalls, and T5 retained all 28.

| Variant | T4 HPM cycles | Added instruction and data waits | Change in flush and other stalls | T5 HPM cycles |
|---|---:|---:|---:|---:|
| EarlyBranch | 321,582 | +140,012 | -20,500 - 4 | 441,090 |
| Forward | 341,587 | +140,012 | 0 | 481,599 |

## Reproduction

Run from the repository root with the completed T4 and T5 sources. The
observation traces recorded `aafbc663e299eec52ac8410e283c1c3abe5f36f9-dirty`
because the implementation changes were still local. Both variants used
the same Dhrystone ELF (SHA-256
`c7cabbfdd4406ee8e8e50b4328f19c9e7533512e67417de86a30d4a54ed59200`).

```bash
out=$(mktemp -d "$PWD/build/t5-q1.XXXXXXXX")
for v in EarlyBranch Forward; do
  make -C 5-soc bench-one VARIANT="$v" ARCH=rv32im_zicsr RAM_WAIT=0 \
    BENCH_OUT="$out/$v.csv" || exit 1
  grep ',dhrystone,' "$out/$v.csv"
done

elf="$PWD/build/sw/mycpu/rv32im_zicsr/dhrystone.elf"
make -C 4-pipeline sim VARIANT=EarlyBranch ARCH=rv32im_zicsr ELF="$elf" \
  SIM_ARGS="+retire-log=$out/t4.ret +obs-trace=$out/t4.obs +obs-task=T4 +obs-variant=EarlyBranch"
make -C 5-soc sim VARIANT=EarlyBranch ARCH=rv32im_zicsr ELF="$elf" \
  SIM_ARGS="+retire-log=$out/t5.ret +obs-trace=$out/t5.obs +obs-task=T5 +obs-variant=EarlyBranch"
```

For this ELF, count from the cycle after the `mcountinhibit` write at
`0x80002130` through the write at `0x80002010`. The marker cycles were
13869 and 335451 on T4, and 19363 and 460453 on T5. Subtracting the first
marker cycle from the second reproduces each EarlyBranch HPM total.

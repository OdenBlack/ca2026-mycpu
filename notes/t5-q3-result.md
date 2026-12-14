# T5 Q3 - RAM and VGA store timing

The VGA palette loop averaged **7.97 cycles per store**, compared with
**6.97 for RAM**. Both matched the [prediction](t5-q3.md) pushed in
`383f666`. Each iteration included one store, a decrement and a branch.
The extra cycle on every VGA write accounted for all 100 additional cycles.

## Measurement

The [vgastore test](../software/programs/vgastore/main.S) in `9bd9fb3` ran
on Forward with `ARCH=rv32im_zicsr` and `RAM_WAIT=0`. The two loops used
identical instruction words for `sw`, `addi` and `bne`. Each wrote
`0x00FF0000` 100 times with all four byte strobes set. Both readbacks
returned that value, and the program printed `vgastore: ok`.

| Metric | RAM predicted | RAM measured | VGA predicted | VGA measured |
|---|---:|---:|---:|---:|
| Stores | 100 | 100 | 100 | 100 |
| Retired instructions | 300 | 300 | 300 | 300 |
| `hpm1` divider busy | 0 | 0 | 0 | 0 |
| `hpm2` taken branch or jump | 99 | 99 | 99 | 99 |
| `hpm3` trap taken | 0 | 0 | 0 | 0 |
| `hpm4` load-use stall | 0 | 0 | 0 | 0 |
| `hpm5` flush bubble | 198 | 198 | 198 | 198 |
| `hpm6` instruction wait | 99 | 99 | 99 | 99 |
| `hpm7` data wait | 100 | 100 | 200 | 200 |
| `hpm8` other | 0 | 0 | 0 | 0 |
| **Cycles** | **697** | **697** | **797** | **797** |
| **Cycles per store** | **6.97** | **6.97** | **7.97** | **7.97** |

Each window starts when the first `sw` enters MEM and includes the cycle
when the last `bne` retires. Starting at the first store's retirement
would miss its wait cycles. The full run took 1,924 cycles and retired
780 instructions, including boot, setup, readbacks and console output.

| Loop | Destination | First store PC | Last branch PC | CPU cycles, inclusive |
|---|---|---|---|---|
| RAM | `0x80001D04` | `0x80000078` | `0x80000080` | 100 to 796 |
| VGA | `0x20000040` | `0x80000090` | `0x80000098` | 800 to 1596 |

The counters were configured before both loops. For each counter, subtract
the sample at the first cycle from the sample one cycle after the last.
The deltas agree with the retirement log and the per-cycle MEM stalls.
For both loops, EX/MEM forwarding supplied the updated loop count to
`bne`. Each of the 99 taken branches caused two flush bubbles and one
instruction wait. The final branch fell through. The common cost was
`300 + 198 + 99 = 597` cycles. The [HPM partition](../docs/hpm-events.md)
treats `hpm2` as an occurrence count. The 300 retired instructions
already include those branches. Adding the data waits gives 697 and 797
cycles.

## First store on each path

The [crossbar](../5-soc/src/main/scala/mycpu/soc/Axi4LiteXbar.scala)
decodes the write address, routes the data to the same slave and remembers
which slave owes the B response. RAM has a dedicated data port. Its first
AW and W handshakes occurred at C100, followed by the B handshake at C101.
The store retired at C101 after one MEM stall.

The VGA path goes through
[MemPortSlave](../5-soc/src/main/scala/mycpu/soc/MemPortSlave.scala).
These are pre-edge samples at its AXI slave port (`SimTop.shell_3`).
The separate master row shows the signal before the crossbar.

| Signal | C800 | C801 | C802 |
|---|---:|---:|---:|
| FST tick | 5328 | 5330 | 5332 |
| AWVALID | 1 | 0 | 0 |
| AWREADY | 1 | 0 | 1 |
| WVALID | 1 | 0 | 0 |
| WREADY | 1 | 0 | 1 |
| BVALID | 0 | 0 | 1 |
| BREADY | 0 | 1 | 1 |
| Data master BREADY | 1 | 1 | 1 |
| VGA MemPort req.valid | 0 | 1 | 0 |
| VGA MemPort req.ready | 1 | 1 | 1 |
| VGA MemPort resp.valid | 0 | 1 | 0 |
| MEM stall | 1 | 1 | 0 |
| Store retired | 0 | 0 | 1 |

- **C800.** AW and W transfer together into separate one-entry queues.
  The crossbar has yet to register the two transfers, so slave BREADY
  is low even though the data master is ready.
- **C801.** The crossbar now forwards BREADY. Both queues are full, so
  AWREADY and WREADY are low. VGA accepts the buffered write and answers
  on its MemPort in this cycle. The adapter captures that response at
  the edge. AXI BVALID is still low, so the store stays in MEM.
- **C802.** The queues are empty again. The registered response drives
  BVALID high with `BRESP=OKAY`. The B handshake completes the store.

The crossbar was ready for the response at C801. The extra cycle came
from the adapter's buffered request and registered response. All 100 VGA
stores waited two cycles each, while all 100 RAM stores waited one.
Each wait held a valid store in MEM and incremented `hpm7`. Instruction
waits remained at 99 in both runs.

## Reproduction

Run from the repository root with the completed T4 and T5 implementation.
The Scala changes were local during measurement. Repeating the run at
the test commit reproduced the original ELF and all counter deltas.

```bash
mkdir -p build
out=$(mktemp -d "$PWD/build/t5-q3.XXXXXXXX")
elf="$PWD/build/sw/mycpu/rv32im_zicsr/vgastore.elf"
make -C software vgastore ARCH=rv32im_zicsr PLATFORM=mycpu
make -C 5-soc sim VARIANT=Forward ARCH=rv32im_zicsr RAM_WAIT=0 ELF="$elf" \
  SIM_ARGS="+trace=$out/vgastore.fst +retire-log=$out/vgastore.ret +obs-trace=$out/vgastore.obs +obs-task=T5 +obs-variant=Forward"
echo "$out"
```

Use the loop labels in the disassembly if addresses change. In the FST,
locate the first store with `io_obs_pipe_memory_valid` and
`io_obs_pipe_memory_pc`, then the final branch with `io_retire_valid` and
`io_retire_bits_pc`. Sample `cpu.csr.mcycle`, `minstret` and
`hpm_counters_0` through `hpm_counters_7` at the window boundaries.
Compare the VGA adapter's `io_axi_*` pins with the master's `io_obs_bus_*`
signals. The retired store records identify the address and data on
each iteration.

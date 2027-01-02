# Zero-wait reference model

Run from the WSL repository root with the RISC-V toolchain on PATH.

```bash
f=build/strbench/pilot.D0fvus1x
scripts/strbench/model.py "$f/strbench.elf" pico2 Forward "$f/cases-pilot.csv" --calls 128 --components build/strbench/pilot-components.csv > build/strbench/pilot-predicted.csv
python3 -B scripts/strbench/test_model.py build/strbench/cases-tuning.csv
python3 -B scripts/strbench/check-model.py "$f" pilot
scripts/strbench/model.py build/strbench/model-dev/t2.elf four EarlyBranch build/strbench/cases-tuning.csv --calls 2 --components build/strbench/four-eb-parts.csv > build/strbench/four-eb.csv
```

The prediction goes to stdout in collector column order. Each invocation replaces the component CSV. Use `--components FILE` for separate runs. Supply the original cases table for the ELF. The model checks the linked code shape and call count but does not authenticate the case table against the embedded data. Run `python3 -B scripts/strbench/verify-section2.py` to regenerate the combined sixteen-call table after checking both tuning runs and all path CSVs.

## Reading a prediction

Start with `function(3, 0, 0, 2, base)`. The offsets are relative to the aligned buffers. The last argument is the linked function address. The first differing index is 2. Entry, tail check, setup, two equal byte pairs, one differing pair and return produce 26 instructions and six taken transfers. The function costs 38 cycles before the caller. Component CSV counts include repetitions and the PC identifies the first instruction of the piece.

## Rules and scope

The model assumes zero waits and no traps or division. The Forward rules in `4-pipeline/README.md` (pipeline variants, hazards and counters) give two lost slots per taken transfer. Each word iteration has one stall from the second lw at function offset 72 to bne at 76. The byte path separates the second lbu at 44 from beq at 56 by two increments. The harness separates lw from jalr by three moves. No outstanding load dependency crosses the call or return in the inspected builds.

For M calls, the ordinary harness contributes 11M instructions and 2M−1 transfers. The boundary contributes four instructions plus the initialization sequence between the start call and loop, two transfers and four other cycles. Pilot has two initialization instructions and smoke has four. The serialization rule in `4-pipeline/src/main/scala/mycpu/pipeline/CPU.scala` lines 483–491 and the old inhibit value in `3-csr-trap/src/main/scala/mycpu/csrtrap/CsrFile.scala` lines 157–159 and 346 place two bubbles after enable and two before disable within the region.

## Computing a region from the linked code

Use the [T4 README](../../4-pipeline/README.md) rules for every row below. T4-02 gives the producer and consumer stages, T4-03 the redirect cost, T4-04 serialization and T4-05 retirement and bubble classification. Let I, B, S, F and O stand for minstret and events 2, 4, 5 and 8. For each retired PC, increment I by one. Increment B only for a taken conditional branch or a jump. Charge F = B for EarlyBranch and F = 2B otherwise. After checking divider, trap and both waits are zero, mcycle = I + S + F + O.

The case selects the PC sequence. For each source, let d be its issue distance from the most recent producer, including previous stalls and flushes. Set g = 3 on Stall, or 1 + isLoad + isEarlyControl otherwise. Charge S = max(0, max over sources of g − d) to the consumer. This recurrence spans blocks. The component table records each limiting dependency as `producerPC:opcode:register:d:g:occurrences` in `causes`. A vertical bar separates distinct causes at one consumer PC. Ties select the first limiting operand. Sum (g − d) × occurrences to recover event 4 without double counting. Each CSV row already includes repetitions.

### Caller and boundary terms

| Piece | I | B | Event rule |
|---|---:|---:|---|
| Enable return and setup | 1 + setup length | 1 | T4-04 and T4-05, O = 2 |
| Argument loads and moves | 4M | 0 | T4-02, three moves cover the pointer load |
| Indirect call | M | M | T4-03 |
| Ordinary normalization and loop | 6M | M−1 | T4-02 and T4-03, final branch falls through |
| Two-call normalization and loop, including continuation | 5M+2 | 2 | Substitute for the previous row only when M = 2 in the trace ELF |
| Stop call, mask and disabling write | 3 | 1 | T4-04 and T4-05, O = 2 |

The enabling write is excluded and the disabling write included. The return waits behind the enabling CSR in EX and MEM. Its two bubbles reach MEM after counting starts. The disabling CSR waits for the preceding mask instruction in EX and MEM. These bubbles reach MEM before counting stops. No extra data stall is charged to the CSR. In the ordinary tuning loop, Stall waits two cycles from srli to sub and one from sub to the accumulator add. The two-call loop places the add directly after sub, raising the second wait to two. The null control isolates this cost. Subtract the two-instruction empty return (one taken transfer) per call from the null row to obtain the caller alone.

### Callee block map

The PC column gives hexadecimal suffixes after 0x80000 for the sixteen-call ELF only. All counts below are per visit before multiplying by M. Parentheses give (I, B). For a conditional ending a block, b is one when its target is selected and zero on fall-through. Apply the same T4-02 recurrence and T4-03 penalty to every block, including edges between rows. A final subtraction and return or a zero assignment and return costs (2, 1). No callee contributes O.

| Symbol | Entry and head checks | Blocks, back edges and exits |
|---|---|---|
| empty | 048 constant result | 04c return, total (2, 1) |
| rt | 050 length (1, b), nonempty setup 054 (2, 1) | 060 byte block (5, b) branches on equality to 05c (1, b). End goes to 07c, mismatch to 074. |
| picos_memcmp | 3ec index init (1, 0), 3f0 guard (1, b) | 3fc indexed byte block (6, b) branches back to guard. Guard fall-through returns at 3f4, mismatch at 414. |
| pico2_memcmp | 458 length (2, b), 460 alignment (3, b) | 49c word test (3, b), equal update 4a8 (4, b) loops to 49c or falls through to 4b8 (1, b). Byte setup 46c (4, 1), 480 (5, b) loops via 47c (1, b). Exits 494 and 4bc. |
| words | 2cc alignment (3, b), 2d8 length (2, b) | 31c word test (3, b), equal update 30c (4, b) falls through to 31c or exits to 2e0 (1, b). Mismatch jump 328 (1, 1). Setup 2e4 (2, 1), byte 2f0 (5, b), guard 2ec (1, b). Exits 304 and 32c. |
| four | 334 alignment (3, b), 340 block guard (2, b) | 3d0, 39c, 3a8, 3b4 each test one word (3, b). First mismatch uses 3dc (1, 1), later mismatches branch to 350. Update 3c0 (4, b) falls through to 3d0 or selects 348 (2, b). |
| four remainder | 350 setup (2, 1), 368 word (3, b), 358 update (4, b) | Update falls through to 368 or branches to 3e0 (1, b). Byte setup 374 (2, 1), 380 (5, b) loops via 37c (1, b). Exits 394 and 3e4. |

The two buffers use the repeating 23-byte pattern in main.c. When k < n, b1 and b2 replace the pair at k, and the reversed pair replaces the next byte if it exists. Branch decisions use actual loaded bytes. The six references only test equality before returning a difference. The sign changes the normalized value without changing the caller's instruction sequence.

For Forward pico2 the equal256 minus equal32 pilot difference gives 71,680 / (128 × 56) = 10 cycles per word. In the sixteen-call tuning ELF, null takes 315 cycles, zero-length pico2 takes 395 and aligned first-byte mismatch at n = 256 takes 699. Relative to the four-cycle null function the per-call increments are (395 − 315) / 16 = 5 and (699 − 315) / 16 = 24. The inferred 9 and 28 cycles independently check the entry and exit paths.

## Three pipeline variants

The original Piece and function helpers in model.py are the independent Forward pico2 formula check. The predicted counters now come from reference.py. Its walk function executes the relevant RV32 subset starting at empty, rt, picos_memcmp, pico2_memcmp, words or four. It constructs the two buffers from main.c and the case table, including the swapped pair after a mismatch. It follows actual branch targets until the return. The component CSV groups executed instructions by scope, phase and PC. A phase is a coarse label. Use the PC to identify the exact instruction in the disassembly.

Under T4 README Hazards (T4-02), each source requires a minimum distance from its most recent writer. Stall needs three issue slots. Forward needs one for an ALU producer and two for a load. EarlyBranch adds one to the Forward distance when the consumer is a branch or jalr in ID. The consumer waits for the latest required slot. A taken transfer advances the next issue by two extra slots on Stall and Forward, one on EarlyBranch. Counter event 4 includes ALU dependencies on Stall. CSR serialization is accounted separately in event 8.

The references do not read ra until return. The call's redirect and the three argument moves cover live input hazards. A return separates an ALU-produced result from the caller's slt by enough slots even on Stall. This permits multiplying the callee counts by CALLS. Check this assumption again for new binaries.

## Tuning layouts

For the two-call tuning ELF the loop has ten instructions per iteration and an extra addi/jal pair after the first iteration. There are two initialization instructions. The 16-call tuning ELF initializes the counter before measurement and has one in-region initialization instruction. The 11M rule above applies to the ordinary loop only. The loader checks the loop shape and rejects unknown patterns. These rules target the inspected reference builds.

All 72 pilot and one smoke records matched existing measurements. Each tuning ELF has 16,272 predicted regions across the three variants and six implementations. Every region matched the RTL counters at both call counts.

## Path and counter checks

For each variant, run the following from the repository root, substituting its name for Forward.

```bash
v=Forward
python3 -B scripts/strbench/paths.py build/strbench/tuning-$v.retire.xz build/strbench/model-dev/t2.elf all > results/strbench/paths/$v.csv
python3 -B scripts/strbench/crossovers.py build/strbench/model-dev/t16.elf
```

The trace reader processes one region at a time between the enable and disable writes. It checks PC continuity, decodes the signed B immediate and counts taken branches and all jal/jalr transfers. The ELF symbol sizes bound the function records. For both invocations the function PC sequence, instruction count, taken count and return must match the predicted path. Region counts include the harness. The separate trace-2.csv and tuning.csv contain the collected RTL counters. Each variant has 5,424 regions and 10,848 trace calls.

## Length sweep

The difference is four minus pico2 in region cycles. Negative means four wins. Each offset pair has separate equal and first-byte series. At length zero both refer to the same input. After 32 bytes, extending equal input by 16 preserves the tail and adds one unrolled block, four word iterations or 16 byte iterations. A first mismatch exits before those iterations. For each residue the script uses the modeled increment from lengths 32–47 to 48–63 and verifies it by direct walks at 64–95, 256, 1024, 4095 and 4096. No measurements determine this increment. All 1,827 distinct in-grid comparisons matched RTL. The non-losing suffix begins one length after the final loss, or is absent if the final length loses.

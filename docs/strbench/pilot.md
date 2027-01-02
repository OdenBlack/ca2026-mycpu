# Reproducing the memcmp pilot

The T4 runs used rv32im_zicsr, zero instruction and data waits, six inputs, four implementations and 128 calls per interval. The 72 keys match CA2026-memcmp-pilot.csv after mapping byte to rt and tool to pico2. The original difference bytes from pilot/test.c were retained at index 0 (0, 1) and index 255 (255, 254). The new harness fills the equal prefixes with a repeating 23-byte pattern and swaps the pair at the next byte when present. The first mismatch index is preserved. Both before and after each run, check-rv32emu passed 19 programs. Existing tracked edits were unchanged. The build manifest records a working tree with local edits.

## Acceptance checks

Subtract equal32 from equal256. The extra 224 bytes represent 56 words per call, or 7168 words per interval. All fixed checks passed.

| Pipeline | pico2 cycle delta | Cycles/extra word | Instructions/extra word | rt cycle delta | rt instruction delta |
|---|---:|---:|---:|---:|
| forward | 71680 | 10 | 7 | 229376 | 172032 |
| earlybranch | 71680 | 10 | 7 | 200704 | 172032 |
| stall | 78848 | 11 | 7 | 229376 | 172032 |

## Why the counts differ

All deltas below are new minus proposal. Every nonzero delta is classified as harness. Divider, taken, trap, flush, I-wait, D-wait and other have zero delta in every row. The cycle partition holds in all 72 intervals. The companion CSV records all ten counters.

* H1. The original runtime loop at 0x80000350 in the proposal ELF has seven instructions per call. The current loop at 0x800001fc has eleven. Loading the volatile function pointer adds one instruction and normalizing the result sign adds three. Both loops initialize the counter and sum inside the interval. The old loop stores the sum to sink before stopping. Removing that store gives 4 × 128 − 1 = 511 additional retired instructions.
* H2. The other three original loops initialize the counter and sum before the interval. The new harness includes both initializations. The delta is 4 × 128 + 2 − 1 = 513 instructions.
* On Stall the extra 256 load_use cycles per interval correspond to two additional dependency stalls per call. The new sign normalization consumes the immediately preceding shift result in sub at 0x80000218. This is consistent with the aggregate difference, but the exact stall PC has not been independently traced. Forward and EarlyBranch have no extra stalls.

## Per-interval differences

| Pipeline | Case | Implementation | Cycles | Instructions | Load-use | Reason |
|---|---|---|---:|---:|---:|---|
| Stall | equal8 | rt | +767 | +511 | 256 | H1 |
| Stall | equal8 | pico2 | +769 | +513 | 256 | H2 |
| Stall | equal8 | word | +769 | +513 | 256 | H2 |
| Stall | equal8 | four | +769 | +513 | 256 | H2 |
| Stall | equal32 | rt | +767 | +511 | 256 | H1 |
| Stall | equal32 | pico2 | +769 | +513 | 256 | H2 |
| Stall | equal32 | word | +769 | +513 | 256 | H2 |
| Stall | equal32 | four | +769 | +513 | 256 | H2 |
| Stall | equal256 | rt | +767 | +511 | 256 | H1 |
| Stall | equal256 | pico2 | +769 | +513 | 256 | H2 |
| Stall | equal256 | word | +769 | +513 | 256 | H2 |
| Stall | equal256 | four | +769 | +513 | 256 | H2 |
| Stall | equal256_offset1 | rt | +767 | +511 | 256 | H1 |
| Stall | equal256_offset1 | pico2 | +769 | +513 | 256 | H2 |
| Stall | equal256_offset1 | word | +769 | +513 | 256 | H2 |
| Stall | equal256_offset1 | four | +769 | +513 | 256 | H2 |
| Stall | first_diff256 | rt | +767 | +511 | 256 | H1 |
| Stall | first_diff256 | pico2 | +769 | +513 | 256 | H2 |
| Stall | first_diff256 | word | +769 | +513 | 256 | H2 |
| Stall | first_diff256 | four | +769 | +513 | 256 | H2 |
| Stall | last_diff256 | rt | +767 | +511 | 256 | H1 |
| Stall | last_diff256 | pico2 | +769 | +513 | 256 | H2 |
| Stall | last_diff256 | word | +769 | +513 | 256 | H2 |
| Stall | last_diff256 | four | +769 | +513 | 256 | H2 |
| Forward | equal8 | rt | +511 | +511 | 0 | H1 |
| Forward | equal8 | pico2 | +513 | +513 | 0 | H2 |
| Forward | equal8 | word | +513 | +513 | 0 | H2 |
| Forward | equal8 | four | +513 | +513 | 0 | H2 |
| Forward | equal32 | rt | +511 | +511 | 0 | H1 |
| Forward | equal32 | pico2 | +513 | +513 | 0 | H2 |
| Forward | equal32 | word | +513 | +513 | 0 | H2 |
| Forward | equal32 | four | +513 | +513 | 0 | H2 |
| Forward | equal256 | rt | +511 | +511 | 0 | H1 |
| Forward | equal256 | pico2 | +513 | +513 | 0 | H2 |
| Forward | equal256 | word | +513 | +513 | 0 | H2 |
| Forward | equal256 | four | +513 | +513 | 0 | H2 |
| Forward | equal256_offset1 | rt | +511 | +511 | 0 | H1 |
| Forward | equal256_offset1 | pico2 | +513 | +513 | 0 | H2 |
| Forward | equal256_offset1 | word | +513 | +513 | 0 | H2 |
| Forward | equal256_offset1 | four | +513 | +513 | 0 | H2 |
| Forward | first_diff256 | rt | +511 | +511 | 0 | H1 |
| Forward | first_diff256 | pico2 | +513 | +513 | 0 | H2 |
| Forward | first_diff256 | word | +513 | +513 | 0 | H2 |
| Forward | first_diff256 | four | +513 | +513 | 0 | H2 |
| Forward | last_diff256 | rt | +511 | +511 | 0 | H1 |
| Forward | last_diff256 | pico2 | +513 | +513 | 0 | H2 |
| Forward | last_diff256 | word | +513 | +513 | 0 | H2 |
| Forward | last_diff256 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | equal8 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | equal8 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | equal8 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | equal8 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | equal32 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | equal32 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | equal32 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | equal32 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | equal256 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256_offset1 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | equal256_offset1 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256_offset1 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | equal256_offset1 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | first_diff256 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | first_diff256 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | first_diff256 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | first_diff256 | four | +513 | +513 | 0 | H2 |
| EarlyBranch | last_diff256 | rt | +511 | +511 | 0 | H1 |
| EarlyBranch | last_diff256 | pico2 | +513 | +513 | 0 | H2 |
| EarlyBranch | last_diff256 | word | +513 | +513 | 0 | H2 |
| EarlyBranch | last_diff256 | four | +513 | +513 | 0 | H2 |

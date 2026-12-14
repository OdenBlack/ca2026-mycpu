# T5 Q2 - RAM wait states on qrcode-table-H

With `RAM_WAIT=2`, Forward measured **3.662 CPI**, up from **1.839** at
`RAM_WAIT=0`. The [prediction](t5-q2.md) was 3.741 CPI, or 3,828,341
cycles. The run finished **81,818 cycles earlier**. More fetches were discarded
than expected, but most data waits overlapped the three-cycle fetch
interval. Adding a separate cycle for every load and store counted that
time twice.

## Measurement window

Both runs used the same `rv32im_zicsr` ELF. Only the H row of the QR benchmark
is included. The prediction used the HPM window, so the comparison below
uses `hpm_cycles / hpm_instret`. The program's separate counter reads cover
a slightly shorter interval (1,023,198 instructions in both runs).

| Quantity | Wait 0 measured | Wait 2 predicted | Wait 2 measured |
|---|---:|---:|---:|
| Instruction AR handshakes | 1,528,963 | 1,157,258 | 1,205,473 |
| RAM loads (data AR) | 156,938 | 156,938 | 156,938 |
| RAM stores (data AW) | 53,917 | 53,917 | 53,917 |
| `hpm_instret` | 1,023,214 | 1,023,214 | 1,023,214 |
| `hpm_cycles` | 1,882,120 | 3,828,341 | 3,746,523 |
| CPI | 1.839 | 3.741 | 3.662 |

## One fetch and one load on the bus

The following digital waveform shows the values just before six rising
edges in the wait-2 FST. A handshake occurs when VALID and READY are both
high. The two selected requests start together at cycle 7,927,094.

```text
Cycle 7,927,0xx     92     93     94     95     96     97
Selected transfer                 AR    wait   wait     R

Fetch ARVALID    ______________|------|_____________|------
      ARREADY    ______________|------|_____________|------
      RVALID     ______________|------|_____________|------
      RREADY     ------------------------------------------

Load  ARVALID    ______________|------|____________________
      ARREADY    ______________|------|_____________|------
      RVALID     ___________________________________|------
      RREADY     ------------------------------------------
```

| Master | AR address at 7,927,094 | R data at 7,927,097 | RRESP |
|---|---|---|---|
| Instruction | `0x80000100` | `0x00040593` | OKAY |
| Data | `0x803FFF74` | `0x00000003` | OKAY |

The load is `lw a2, 4(sp)` at PC `0x800000F8`. Each response arrives three
cycles after its address handshake, with two intervening wait cycles.
The instruction response at 7,927,094 belongs to the previous fetch at
`0x800000FC`. At 7,927,097 the instruction master accepts the selected
response and issues the next address, `0x80000104`, on the same edge.
This load adds no time to the interval between those two fetch requests.

## Where the extra 1,864,403 cycles went

| HPM event | Wait 0 | Wait 2 | Change |
|---|---:|---:|---:|
| `hpm1` divider busy | 176,936 | 176,936 | 0 |
| `hpm2` taken branch or jump | 134,044 | 134,044 | 0 |
| `hpm3` trap taken | 0 | 0 | 0 |
| `hpm4` load-use stall | 68,949 | 68,949 | 0 |
| `hpm5` flush bubble | 268,088 | 268,088 | 0 |
| `hpm6` instruction wait | 134,044 | 1,576,771 | +1,442,727 |
| `hpm7` data wait | 210,855 | 632,565 | +421,710 |
| `hpm8` other | 34 | 0 | -34 |

- **Instruction waits.** The normal spacing between fetches grew from one
  cycle to three. When ID has no instruction, a wait bubble can enter the
  pipeline. It counts in `hpm6` when it reaches MEM. A data access holding
  MEM prevents that advance, so multiplying the number of fetches by two
  would overcount instruction waits.
- **Data waits.** Each of the 156,938 loads and 53,917 stores waited three
  cycles for R or B instead of one. This adds `210,855 * 2 = 421,710`
  cycles to `hpm7`. A cycle with a data wait counts only once, even if the
  instruction master is also waiting.
- **Other stalls.** With no added RAM wait, ID lost 24 cycles with
  `serial_wait` asserted and 10 more with only `behind_serial` asserted.
  Slower instruction delivery let the older instructions advance before
  the next instruction needed to issue. Neither condition cost an extra
  issue cycle in the wait-2 run.
- **Unchanged events.** The divider still held EX for `5,204 * 34` cycles.
  Forward still resolved 134,044 redirects in EX, with two flush bubbles
  each. Both runs recorded 68,949 load-use stalls and no traps.

The [HPM partition](../docs/hpm-events.md) assigns each non-retiring cycle
to one event. Events 2 and 3 count occurrences separately. Since retirement
was unchanged, the entire increase is `1,442,727 + 421,710 - 34 = 1,864,403`.

## Reconciling the prediction with the trace

**Discarded fetches.** Between redirects, count accepted instruction ARs
and subtract successful fetch queue dequeues into ID. At each flush, count
the remaining requests as discarded and restart the balance at zero. This
includes requests still waiting for a response. The window began and ended
with two requests outstanding or queued, so the boundary terms cancel.

| Fetches discarded per redirect | Redirects | Discarded fetches |
|---:|---:|---:|
| 1 | 85,832 | 85,832 |
| 2 | 48,210 | 96,420 |
| 3 | 1 | 3 |
| 4 | 1 | 4 |
| **Total** | **134,044** | **182,259** |

Forward can already have several younger fetches queued or in flight when
EX redirects. The average was 1.36 discarded fetches per redirect. The
one-per-redirect estimate missed 48,215 fetches, adding 144,645 cycles to
the three-cycle fetch term. The number of discarded requests can vary even
when the pipeline loses two flush bubbles per redirect.

**Fetch spacing.** The table counts intervals ending at an instruction AR
handshake in the HPM window. The preceding AR was at 7,927,061 and the last
AR was at 11,673,584, so these intervals span exactly the HPM cycle count.

| AR-to-AR interval | Count | Extra cycles beyond three per fetch |
|---|---:|---:|
| 3 cycles | 1,200,265 | 0 |
| 4 cycles, overlapping a data wait | 4 | 4 |
| 28 cycles, with a division or remainder in EX | 5,204 | 130,100 |

The 28 cycles include the three already charged for a fetch. Each long
interval therefore adds 25 cycles. This measures the effect on fetch
spacing while the divider still takes 34 stall cycles. Similarly, only
four extra cycles appear in the data-related fetch gaps. The HPM table
and the fetch intervals describe the same elapsed time from different
points in the pipeline. Adding their totals would double-count cycles.

| Cost in the fetch model | Predicted | From AR intervals | Change |
|---|---:|---:|---:|
| Three cycles per fetch | 3,471,774 | 3,616,419 | +144,645 |
| Additional load and store cycles | 210,855 | 4 | -210,851 |
| Additional division cycles | 145,712 | 130,100 | -15,612 |
| **Total** | **3,828,341** | **3,746,523** | **-81,818** |

## Reproduction

The prediction was pushed in `d161a0ece965` before the wait-2 run. The T4
and T5 Scala changes were still local during measurement. Run from the
repository root with the completed sources. The QR ELF SHA-256 was
`e9841fe79e2e01af4284cb971055ab397937784155774723e11f29be0272ca51`.

```bash
mkdir -p build
out=$(mktemp -d "$PWD/build/t5-q2.XXXXXXXX")
elf="$PWD/build/sw/mycpu/rv32im_zicsr/qrcode.elf"
for w in 0 2; do
  start=3700000
  if [ "$w" = 2 ]; then start=7500000; fi
  make -C 5-soc bench-one VARIANT=Forward ARCH=rv32im_zicsr RAM_WAIT="$w" \
    BENCH_OUT="$out/w$w.csv" || exit 1
  grep ',qrcode-table-H,' "$out/w$w.csv"
  sha256sum "$elf"
  make -C 5-soc sim VARIANT=Forward ARCH=rv32im_zicsr RAM_WAIT="$w" ELF="$elf" \
    SIM_ARGS="+trace=$out/w$w.fst +trace-start=$start +retire-log=$out/w$w.ret" || exit 1
done
```

Use the final pair of `mcountinhibit` writes for H. Count from the cycle
after PC `0x80002D40` through PC `0x80002C20`, inclusive. The zero-based
windows were 3,974,267 through 5,856,386 and 7,927,062 through 11,673,584.
Sample `i_master.io_axi_ar_*` and `io_axi_r_*` for fetches, and
`io_obs_bus_ar_*`, `io_obs_bus_r_*` and `io_obs_bus_aw_*` for data.
The RAM load and store handshake counts match the retirement logs in both
windows.

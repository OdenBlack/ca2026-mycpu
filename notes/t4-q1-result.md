# T4 Q1 — Measurement and comparison

I ran `EarlyBranch` on the same `rv32im_zicsr` Dhrystone build with zero waits and my assigned `I_WAIT=1, D_WAIT=3`. The English prediction was pushed before measurement. The benchmark confirmed commit `d58a5e6f4d` at startup. CPI uses `cycles / instret` over the Dhrystone scoring interval. [Prediction before measurement](https://github.com/OdenBlack/ca2026-mycpu/blob/d58a5e6/notes/t4-q1.md)

| Metric | Zero-wait baseline | Prediction | Measured with assigned settings |
|---|---:|---:|---:|
| Scored cycles | 321,538 | 654,556 | 613,548 |
| Retired instructions | 243,020 | 243,020 | 243,020 |
| CPI | 1.323 | 2.693 | 2.525 |
| Redirects (`hpm2`) | 43,509 | 43,509 | 43,509 |
| Flush bubble cycles (`hpm5`) | 43,509 | 43,509 | 23,009 |
| Fetch wait cycles (`hpm6`) | 0 | 43,509 | 23,009 |
| Data wait cycles (`hpm7`) | 0 | 289,509 | 289,509 |

**Data waits**

Excluding MMIO such as UART, the zero-wait trace contained 58,000 RAM loads and 38,503 RAM stores. Three additional cycles per access give `(58,000 + 38,503) × 3 = 289,509` cycles, matching `hpm7`.

**Fetch depth and redirects**

For fixed instruction latency W, steady fetch begins each cycle with W outstanding requests and 1 queued instruction awaiting ID. Issuing another request that cycle requires 1 free slot, giving minimum depth W + 2. Here W = 1 and depth 4 exceeds the required 3, sustaining one sequential fetch per cycle while ID accepts instructions. A redirect discards the wrong path and restarts fetch at the target. I predicted 1 additional fetch wait cycle per redirect on average. Measured `hpm2` stayed at 43,509, but `hpm6` counted only 23,009 cycles. `hpm2` counts redirects, while `hpm5` and `hpm6` classify lost cycles by the bubbles reaching MEM. Redirect counts alone cannot determine which cycles contribute to `hpm6`.

**Reconciling CPI and cycles**

An extra 292,010 cycles with unchanged retirement increased CPI by about 1.202. The prediction exceeded measurement by 41,008 cycles. I overestimated `hpm6` by 20,500 and expected `hpm5` to remain unchanged, but it also fell by 20,500. Of the remaining 8 cycles, `hpm8` fell from 32 to 28, accounting for 4. The HPM interval exceeded the CPI interval by 48 cycles instead of 44, accounting for another 4. `hpm1` stayed at 0 and `hpm4` at 35,000.

Run the following from the project root. Full output is in `build/q1.csv`. I compared its `dhrystone` row against the zero-wait baseline in `build/bench/t4.csv`.

```bash
make -C 4-pipeline bench-one VARIANT=EarlyBranch ARCH=rv32im_zicsr I_WAIT=1 D_WAIT=3 BENCH_OUT=../build/q1.csv
```

The measured Dhrystone row from the assigned run follows.

```csv
task,variant,arch,benchmark,cycles,instret,cpi,score,score_unit,run_cycles,run_instret,run_cpi,exit,hpm_cycles,hpm_instret,hpm1,hpm2,hpm3,hpm4,hpm5,hpm6,hpm7,hpm8
T4,EarlyBranch+i1+d3,rv32im_zicsr,dhrystone,613548,243020,2.525,463,DMIPS/MHz*1000,686939,273347,2.513,0,613596,243041,0,43509,0,35000,23009,23009,289509,28
```

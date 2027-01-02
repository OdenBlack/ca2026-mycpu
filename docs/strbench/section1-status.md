# Section 1 progress — reference builds

## Reproducibility

The local development branch is codex/strbench in the WSL checkout at ~/computer-architecture/ca2026-strbench. The HW3 repository remains separate. See setup.md for environment variables and results/strbench/toolchain.txt for revisions.

| Check | Outcome |
|---|---|
| Fetch, rv32emu and both strict-alignment PicoLibc builds | Passed |
| Bootcamp and unmodified T4 | 63 tests passed. Forward, EarlyBranch and Stall rebuilt |
| Speed and size member sizes for memcmp, strcmp and strlen | 108/284/140 and 48/32/28 bytes |
| memcmp instruction comparison with the toolchain archives | Matched for both builds |
| Default RV32I and RV32IM_Zicsr software builds | Passed |
| check-no-m and check-identical | Passed for 132 no-M ELFs and 66 program comparisons |
| STRBENCH=1 software build and immediate rebuild | Passed. No PicoLibc recompilation on repeat |
| Incremental CALLS and seed checks | Passed. Pilot inputs are fixed by definition |
| Collector tests | One valid fixture accepted and 14 malformed fixtures rejected |
| Mandatory default T4 check-rv32emu | Original baseline failed the quizzes. After quiz completion 19/19 passed, with 26/26 test programs. |
| Reference case generation | Six pilot, 904 tuning, 33 short (17 equal and 16 first-byte mismatches). Tuning ELFs compiled for two and sixteen calls |
| Formal RTL timing and pilot reconciliation | All 72 pilot regions passed the fixed checks. See [pilot.md](pilot.md). |

The current work covers references only. Candidate compilation, prediction, freeze, and evaluation remain pending. No candidate has been timed or pushed.

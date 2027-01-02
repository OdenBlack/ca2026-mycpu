# Pipeline-Aware String Routines for PicoLibc on MyCPU

## 2026-12-25 — Project start

| Section | Target | Actual |
|---|---|---|
| 2 — Exact reference model | 2026-12-30 | Verified locally, see Section 2 below |
| 4 — Freeze | 2027-01-05 | Pending |
| 6 — Held-out evaluation | 2027-01-10 | Pending |
| 9 — Reapplied patches | 2027-01-14 | Pending |

The schedule reserves January 15–18 for reproduction, recording, and the demonstration. Section 6 depends on the instructor's seed after verification of the pushed freeze.

The development checkout starts from completed HW3 commit 9296999, which descends from the course revision 2fa9cfd. No RTL changes are planned. The proposal pilot is retained as historical evidence. The reference reproduction is separate from candidate timing. Each candidate prediction must be pushed before measurement.

## Section 2 verification

I replayed all three two-call traces and compared 32,544 function invocations with the linked model. Both call counts matched all 16,272 regions independently. The combined sixteen-call table attributes stalls to instruction pairs. The crossover sweep checked 1,827 distinct tuning points. For aligned equal inputs four first wins at 16 bytes on all variants. The full tuning grid has no pico2 tail mismatch. See [model and checks](model.md).

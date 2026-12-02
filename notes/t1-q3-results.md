# T1 Q3：Dhrystone 的每圈成本

兩次使用預設 T1 模型。從作業根目錄執行 `make -C 1-single-cycle verilator`，分別以 `make -C software dhrystone LOOPS=$n BUILD=$run/loops$n` 建置，再執行 `make -C 1-single-cycle sim ELF=$run/loops$n/sw/mycpu/rv32i/dhrystone.elf`。其中 n 為 1200 或 1300，run 為本次 WSL 作業目錄下 build/t1-q3-QZSQoc 的絕對路徑。1200 圈額外傳入 `SIM_ARGS=+retire-log=$run/loops1200.retire`。[量測前預測](https://github.com/OdenBlack/ca2026-mycpu/blob/de7af1a1454ed9009d417a8bbff4620fdbd90e5e/notes/t1-q3.md)

以下在作業根目錄使用預設硬體參數，將兩個 ELF 與模擬輸出分開保存。兩次使用相同的計數方式，1200 圈額外記錄退休訊號。

```bash
run=$(mktemp -d "$PWD/build/t1-q3-XXXXXX")
make -C 1-single-cycle verilator
for n in 1200 1300; do
  make -C software dhrystone LOOPS="$n" BUILD="$run/loops$n"
  args=()
  if [[ "$n" == 1200 ]]; then
    args+=("SIM_ARGS=+retire-log=$run/loops1200.retire")
  fi
  make -C 1-single-cycle sim ELF="$run/loops$n/sw/mycpu/rv32i/dhrystone.elf" \
    "${args[@]}" > "$run/sim$n.log" || break
  grep -E '^perf:|^check:|^cycles=' "$run/sim$n.log"
done
```

| LOOPS | perf: cycles | perf: instret | perf: cycles/loop | 全程 cycles | 全程 instret |
|---:|---:|---:|---:|---:|---:|
| 1200 | 586883 | 586882 | 489 | 619423 | 619423 |
| 1300 | 635783 | 635782 | 489 | 668403 | 668403 |

兩次均印出 `check: PASS`。依預測的線性模型，L = (635783 − 586883) / 100 = 489 cycles/圈，F = 586883 − 1200 × 489 = 83 cycles。L 與兩次印出的整數 cycles/loop 相符。

在 1200 圈的退休紀錄中，只計算以 pc= 開頭的紀錄並從 1 編號。下表列出 CYCLE_LO（0x10001008）和 INSTRET_LO（0x10001010）四次讀取的位置。

| 取樣點 | CYCLE_LO 的紀錄編號／讀值 | INSTRET_LO 的紀錄編號／讀值 | 編號差 |
|---|---|---|---:|
| 起點 | 11052／0x00002b2b | 11092／0x00002b53 | 40 |
| 終點 | 597935／0x00091fae | 597974／0x00091fd5 | 39 |

兩次讀取之間嚴格夾著的其他指令，在起點為 39 筆、終點為 38 筆。INSTRET 的取樣相對於 CYCLE 在起點晚了 40 拍，在終點只晚了 39 拍，量測區間因而短 1 拍。兩種圈數皆有 perf: cycles − perf: instret = 1，全程計數器卻相等，符合取樣偏移的預測。

## 模擬器輸出節錄

t1-q3-QZSQoc/sim1200.log

```text
perf: cycles 586883
perf: instret 586882
perf: cycles/loop 489
perf: DMIPS/MHz*1000 1163
check: PASS
cycles=619423 instret=619423
```

t1-q3-QZSQoc/sim1300.log

```text
perf: cycles 635783
perf: instret 635782
perf: cycles/loop 489
perf: DMIPS/MHz*1000 1163
check: PASS
cycles=668403 instret=668403
```

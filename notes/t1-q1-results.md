# T1 Q1：UART 主控台與硬體停等

兩次實測使用同一個開啟 UART 主控台的 `strings.elf`。divider 8 的預測是 0 拍硬體停等。第二次選 divider 4，估計 `cycles = instret = 37641`。[第一次預測](https://github.com/OdenBlack/ca2026-mycpu/blob/a97cc7fd253331a8866b2e1d173fd5699dbdf3a6/notes/t1-q1.md) · [第二次預測](https://github.com/OdenBlack/ca2026-mycpu/blob/7b1cf502b2977ea579ec4246a4addd5742d67aff/notes/t1-q1-divider4.md)

以下重現指令從 WSL 的作業根目錄執行，沿用完整測試時的工具鏈與 Bootcamp 設定。兩次共用同一份 UART console ELF。實驗時先量 divider 8，再提交第二次預測並量 divider 4。

```bash
make -C software strings CONSOLE_UART=1 BUILD="$PWD/build/uart"
for divider in 8 4; do
  make -C 1-single-cycle sim UART_DIVIDER="$divider" \
    ELF=../build/uart/sw/mycpu/rv32i/strings.elf
done
```

| strings 的主控台 | cycles | instret | 額外硬體停等（拍） |
|---|---:|---:|---:|
| SimCtrl（題目基準） | 33,624 | 33,624 | 0 |
| UART，divider 8（實測） | 41,658 | 41,658 | 0 |
| UART，divider 4（實測） | 36,639 | 36,639 | 0 |

divider 8 比 SimCtrl 多退休 8,034 條指令，UART 輸出路徑包含讀取 STATUS 與判斷 TX_READY 的輪詢。divider 4 比 divider 8 少退休 5,019 條，比預測再少 1,002 條。傳送一個 bit 的時間減半，但每次寫入前要輪詢幾次還取決於當時的 FIFO 狀態，因此額外指令數沒有按相同比例縮放。

如果考慮直接寫入 TXDATA，將會拿掉 while 輪詢，如果 CPU 寫入 TXDATA 時 FIFO 已滿，這條 sw 就必須等到 FIFO 有空位才會完成。等待期間 cycles 持續增加， instret 維持不變，因此整段執行會有 cycles > instret。如果每次寫入時 FIFO 都有空位，且沒有其他硬體停等，則 cycles = instret。

在 Exercise 1.7，`DataBus` 將 UART 的 resp.valid 傳回 CPU。FIFO 滿時，UART 尚未接受寫入，Exercise 1.6 的 io.done 因此維持為假。CPU 保留同一筆寫入請求，直到 UART 接受字元並回應，這條 sw 才完成。

## 模擬器輸出節錄

t1-q1-div8-dioNbM/sim.log

```text
checksum=0x8d1ff097
cycles=41658 instret=41658
```

t1-q1-div4-vc1fFp/sim.log

```text
checksum=0x8d1ff097
cycles=36639 instret=36639
```

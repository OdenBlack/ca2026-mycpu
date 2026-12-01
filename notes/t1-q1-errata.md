# T1 Q1 文字勘誤

原預測：`a97cc7f`，`notes/t1-q1.md`。

預期會是0拍   因為即便FIFO滿了  CPU 也能知道當前 FIFO 是滿的，並不需要額外的 cycles 等待 FIFO 是否有空位，並讓當前while迴圈的輪巡退休並進入下一次輪巡

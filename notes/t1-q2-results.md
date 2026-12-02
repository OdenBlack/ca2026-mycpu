# T1 Q2：1 MiB RAM 上的 quicksort

參數為 `RAM_BYTES=1048576`。已推送的預測是第一筆堆疊寫入會在位址 `0x803ffff4` 觸發 BadAddress。[Q2 預測](https://github.com/OdenBlack/ca2026-mycpu/blob/c32e42a8366ef1acf97810bdde3b4082e0c1ceca/notes/t1-q2.md)

原本的 link.ld 以 4 MiB 配置 RAM，因此 __stack_top = 0x80400000。進入 main 後，`addi sp, sp, -32` 和 sw s1, 20(sp) 使第一次堆疊寫入落在 0x80400000 − 32 + 20 = 0x803FFFF4，超過 1 MiB RAM 的上限 0x800FFFFF。

以下在作業根目錄建立獨立的重現目錄。第一個模擬預期會因 BadAddress 結束。

```bash
run=$(mktemp -d "$PWD/build/t1-q2-XXXXXX")
make -C software quicksort ARCH=rv32i BUILD="$PWD/build"
make -C 1-single-cycle sim RAM_BYTES=1048576 \
  ELF=../build/sw/mycpu/rv32i/quicksort.elf \
  SIM_ARGS="+retire-log=$run/original.retire"
```

在相同 1 MiB 模型上，原 ELF 的模擬器退出碼為 69（外層 make 為 2），最後輸出如下：

```text
sim: halted: cause=5 (bad-address) pc=0x80000194 cycles=820 instret=819
```

退休紀錄顯示，PC 0x80000190 的 ADDI 將 sp 設為 0x803fffe0；下一條 `sw s1,20(sp)` 的有效位址等於 0x803fffe0 + 0x14 = 0x803ffff4。這個位址對齊但沒有對應裝置，DataBus 回覆 error，MemoryAccess 回報 fault，CPU 選擇 BadAddress 並保留 PC。停止紀錄的 `mem=-` 表示寫入未生效。

```text
pc=80000190 inst=fe010113 next=80000194 rd=2 val=803fffe0 mem=- csr=- trap=- halt=0 mip=-
pc=80000194 inst=00912a23 next=80000194 rd=0 val=00000000 mem=- csr=- trap=- halt=5 mip=-
```

修正實驗使用 linker script 副本，將 RAM 的 LENGTH 從 4M 改成 1M，依原設定重新連結 quicksort。堆疊頂端隨之移到 0x80100000。同一條 store 成功寫入 0x800ffff4。模擬器退出碼為 0，輸出為：

```text
n=200 min=-8376441 max=8366059
sorted=1 checksum=0xbbb77bac
cycles=31237 instret=31237
```

沿用上一段的 `$run` 與同一個 1 MiB 模型，以下命令使用 linker script 副本重新連結程式。

```bash
sed 's/LENGTH = 4M/LENGTH = 1M/' software/runtime/link.ld > "$run/link-1m.ld"
make -C software quicksort ARCH=rv32i BUILD="$run/fixed" \
  LDFLAGS="-march=rv32i -mabi=ilp32 -nostdlib -static -T $run/link-1m.ld -Wl,--no-warn-rwx-segments"
make -C 1-single-cycle sim RAM_BYTES=1048576 \
  ELF="$run/fixed/sw/mycpu/rv32i/quicksort.elf" \
  SIM_ARGS="+retire-log=$run/fixed.retire"
```

兩次原始輸出與退休紀錄位於 WSL 作業目錄的 `build/t1-q2-Ulifsr/`（original.log、original.retire、fixed.log、fixed.retire）。

## 模擬器輸出節錄

t1-q2-Ulifsr/original.log

```text
sim: halted: cause=5 (bad-address) pc=0x80000194 cycles=820 instret=819
```

t1-q2-Ulifsr/fixed.log

```text
sorted=1 checksum=0xbbb77bac
cycles=31237 instret=31237
```

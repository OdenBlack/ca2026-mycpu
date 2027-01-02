#!/bin/bash
set -euo pipefail
out=build/picolibc/rv32im_zicsr
dest=results/strbench
mkdir -p "$dest"
{
    echo "MyCPU $(git rev-parse 2fa9cfd)"
    echo "Homework 3 $(git rev-parse 9296999)"
    echo "PicoLibc $(git -C build/picolibc/src rev-parse HEAD)"
    echo "Arm Optimized Routines $(git -C build/aor rev-parse HEAD)"
    command -v riscv-none-elf-gcc
    riscv-none-elf-gcc --version
    verilator --version
    echo "Meson $(meson --version)"
    echo "Ninja $(ninja --version)"
    python3 --version
    cat "$out/.built"
} > "$dest/toolchain.txt"
sha256sum -c "$out/.built"
for o in 2 s; do
    if [[ $o == 2 ]]; then sizes=(108 284 140); lib=libc.a; else sizes=(48 32 28); lib=libc_nano.a; fi
    i=0
    for sym in memcmp strcmp strlen; do
        obj="$out/pico${o}_$sym.o"
        size=$(riscv-none-elf-size "$obj" | awk 'NR==2 {print $1}')
        [[ $size == "${sizes[i]}" ]]
        echo "O$o $sym $size bytes"
        i=$((i+1))
    done
    ref="$RISCV/riscv-none-elf/lib/rv32im/ilp32/$lib"
    scripts/strbench/extract.sh "$ref" memcmp reference "$out/ref$o.o"
    for stem in "pico${o}_memcmp" "ref$o"; do
        riscv-none-elf-objdump -d "$out/$stem.o" | awk '/^[[:space:]]*[0-9a-f]+:/ {print $2}' > "$out/$stem.hex"
        test -s "$out/$stem.hex"
    done
    diff -u "$out/ref$o.hex" "$out/pico${o}_memcmp.hex"
    echo "O$o memcmp matches $lib"
done

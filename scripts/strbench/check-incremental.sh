#!/bin/bash
set -euo pipefail
dir=build/sw/rv32emu/rv32im_zicsr
run() {
    make -s -C software PLATFORM=rv32emu ARCH=rv32im_zicsr STRBENCH=1 STR_IMPLS="rt pico2 picos word four" CALLS="$1" STR_SEED="$2" strbench
    externals/rv32emu/build/rv32emu "$dir/strbench.elf" > "build/strbench/$3.txt"
    cmp "$dir/obj/strbench/expected-pilot.txt" "build/strbench/$3.txt"
    cp "$dir/obj/strbench/cases-pilot.h" "build/strbench/$3.h"
}
run 128 0 start
run 2 0 trace
run 2 1 reseed
grep -q '^result 0 2$' build/strbench/trace.txt
grep -q 'seed 1' build/strbench/reseed.h
run 128 0 restored
cmp build/strbench/{start,restored}.txt
cmp build/strbench/{start,restored}.h
for fn in memcmp rt words four pico{2,s}_{memcmp,strcmp,strlen}; do
    riscv-none-elf-nm "$dir/strbench.elf" | awk -v fn="$fn" '$NF==fn {n++} END {exit n!=1}'
    grep -qw "$fn" "$dir/strbench.map" || [[ "$fn" == rt ]]
done
echo "PASS: changed calls and seed, regenerated fixed pilot header, restored output, unique symbols"

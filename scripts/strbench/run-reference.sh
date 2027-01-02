#!/bin/bash
# Run only the Section 1 references. Never run a candidate from this script.
set -euo pipefail
export RISCV=${RISCV:-$HOME/riscv-none-elf-gcc}
export PATH="$PWD/build/venv/bin:$RISCV/bin:$PATH"
export BOOTCAMP_DIR=${BOOTCAMP_DIR:-$PWD/build/hw3-bootcamp}
export CPATH=$PWD/build/lz4/include LIBRARY_PATH=$PWD/build/lz4/lib
arch=rv32im_zicsr
setname=${1:-smoke}
case "$setname" in
    smoke) impls="pico2"; calls=16; variants="Forward";;
    pilot) impls="rt pico2 word four"; calls=128; variants="Stall Forward EarlyBranch";;
    *) echo "usage: $0 smoke|pilot" >&2; exit 2;;
esac
out="$PWD/build/sw/mycpu/$arch"
dir=$(mktemp -d "$PWD/build/strbench/$setname.XXXXXXXX")
echo "Run directory $dir"
check() {
    make -C software ARCH="$arch" TASK=T4 check-rv32emu > "$dir/$1.log" 2>&1 || {
        grep '^FAIL' "$dir/$1.log" >&2 || tail "$dir/$1.log" >&2
        return 1
    }
}
check before
trap 'check after' EXIT
make -C software PLATFORM=mycpu ARCH="$arch" STRBENCH=1 STR_CASES="$setname" STR_IMPLS="$impls" CALLS="$calls" strbench
cases="$out/obj/strbench/cases-$setname.csv"
cp "$cases" "$dir/"
{
    git rev-parse HEAD
    git status --short
    sha256sum "$out/strbench.elf" "$cases"
    echo "impls=$impls calls=$calls variants=$variants I_WAIT=0 D_WAIT=0"
    riscv-none-elf-nm -n "$out/strbench.elf"
} > "$dir/manifest.txt"
for v in $variants; do
    make -C 4-pipeline sim VARIANT="$v" I_WAIT=0 D_WAIT=0 MAX_CYCLES=0 ELF="$out/strbench.elf" > "$dir/$v.log"
    python3 scripts/strbench/collect.py "$dir/$v.log" --cases "$cases" --impls "$impls" --variant "$v" --i-wait 0 --d-wait 0 --calls "$calls" --out "$dir/$v.csv"
done
if [[ $setname == pilot ]]; then
    awk 'FNR == 1 && NR != 1 {next} {print}' "$dir"/{Stall,Forward,EarlyBranch}.csv > "$dir/pilot.csv"
    test "$(wc -l < "$dir/pilot.csv")" -eq 73
fi
trap - EXIT
check after
if [[ $setname == pilot ]]; then cp "$dir/pilot.csv" results/strbench/; fi

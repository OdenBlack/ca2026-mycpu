#!/bin/bash
set -euo pipefail
lib=$1 sym=$2 name=$3 out=$4
prefix=${CROSS:-riscv-none-elf-}
list=$("${prefix}nm" -A -g --defined-only "$lib" | awk -v sym="$sym" '$NF==sym {split($1,a,":"); print a[2]}')
[[ -n "$list" && "$list" != *$'\n'* ]] || { echo "Expected one global $sym in $lib" >&2; exit 1; }
tmp=$(mktemp "$out.XXXXXX")
trap 'rm -f "$tmp"' EXIT
"${prefix}ar" p "$lib" "$list" > "$tmp"
"${prefix}objcopy" --redefine-sym "$sym=$name" "$tmp"
"${prefix}nm" -g --defined-only "$tmp" | awk -v sym="$name" '$NF==sym {n++} END {exit n!=1}'
mv "$tmp" "$out"

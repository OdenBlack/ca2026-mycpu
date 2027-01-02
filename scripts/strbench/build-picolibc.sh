#!/bin/bash
set -euo pipefail
src=$(realpath "$1")
arch=$2
export CROSS=$3
mkdir -p "$4"
out=$(realpath "$4")
here=$(dirname "$(realpath "$0")")
rm -f "$out/.built"
git -C "$src" rev-parse HEAD > "$out/source.rev"
sed -e "s|@CROSS@|$CROSS|g" -e "s|@ARCH@|$arch|g" "$here/cross.txt.in" > "$out/cross.txt"
for o in 2 s; do
    dir="$out/O$o"
    args=()
    if [[ -d "$dir" ]]; then args+=(--wipe); fi
    meson setup "${args[@]}" -Dmultilib=false -Dtests=false -Dpicocrt=false -Dsemihost=false -Doptimization="$o" --cross-file "$out/cross.txt" "$dir" "$src"
    ninja -C "$dir"
    for f in memcmp strcmp strlen; do
        "$here/extract.sh" "$dir/libc.a" "$f" "pico${o}_$f" "$out/pico${o}_$f.o"
    done
done
sha256sum "$out"/O{2,s}/libc.a > "$out/.built"

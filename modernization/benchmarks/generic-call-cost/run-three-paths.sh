#!/bin/bash
# run-three-paths.sh: Aldor build and development support for run three
# paths.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../../.." && pwd)
cc=${CC:-/usr/bin/clang}
out=${OUT_DIR:-$(mktemp -d /private/tmp/aldor-uniform-dispatch.XXXXXX)}
mkdir -p "$out"

"$cc" --version > "$out/compiler.txt"
"$cc" -std=c99 -O2 -fno-lto -I"$repo/distro/aldor/src" \
	-c "$here/targets.c" -o "$out/targets.o"
"$cc" -std=c99 -O2 -fno-lto -I"$repo/distro/aldor/src" \
	-c "$here/bench.c" -o "$out/bench.o"
"$cc" -std=c99 -O2 -fno-lto "$out/bench.o" "$out/targets.o" \
	-o "$out/bench"
"$cc" -std=c99 -O2 -fno-lto -I"$repo/distro/aldor/src" \
	-S "$here/bench.c" -o "$out/bench.s"
"$cc" -std=c99 -O2 -fno-lto -I"$repo/distro/aldor/src" \
	-S "$here/targets.c" -o "$out/targets.s"
"$out/bench" > "$out/raw.csv"
echo "Artifacts: $out"

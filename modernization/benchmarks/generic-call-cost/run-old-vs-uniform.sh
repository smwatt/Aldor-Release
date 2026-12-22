#!/bin/bash
# run-old-vs-uniform.sh: Aldor build and development support for run old vs
# uniform.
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
: "${ALDORROOT:?Set ALDORROOT to a verified N3V2 build root}"
aldor=${ALDOR:-$ALDORROOT/bin/aldor}
cc=${ALDOR_CC:-/usr/bin/clang}
out=${OUT_DIR:-$(mktemp -d /private/tmp/aldor-old-new-call.XXXXXX)}
mkdir -p "$out"

for mode in old uniform; do
	build="$out/$mode"
	mkdir -p "$build"
	cp "$here/cost.as" "$build/cost.as"
	if [[ "$mode" == old ]]; then
		mode_flag=-Qno-musttail
	else
		mode_flag=-Qmusttail
	fi
	(
		cd "$build"
		ALDORROOT="$ALDORROOT" "$aldor" "$mode_flag" -Qno-inline \
			-Qno-self-tail -Ffm=cost.fm -Fc=cost.c cost.as
		"$cc" -std=c99 -O2 -fno-builtin -fno-lto \
			-I"$ALDORROOT/include" -c cost.c -o cost.o
		"$cc" -std=c99 -O2 -fno-builtin -fno-lto \
			-I"$ALDORROOT/include" -c "$here/aldormain.c" -o aldormain.o
		"$cc" -O2 -fno-lto cost.o aldormain.o \
			-L"$ALDORROOT/lib" -laxllib -lfoam -o run-cost
	)
done

cmp "$out/old/cost.fm" "$out/uniform/cost.fm"
echo "FOAM identical: $(shasum -a 256 "$out/old/cost.fm" | awk '{print $1}')"

# Balanced process order; each process internally reports seven batches per
# arity, two million calls per batch, and its own matched no-call loops.
for i in 1 2 3; do
	if (( i % 2 )); then first=old; second=uniform; else first=uniform; second=old; fi
	"$out/$first/run-cost" > "$out/$first/process-$i.out"
	"$out/$second/run-cost" > "$out/$second/process-$i.out"
done
python3 "$here/compare-old-new.py" "$out"
echo "Artifacts: $out"

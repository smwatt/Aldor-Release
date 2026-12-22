#!/bin/sh
# foam-human-reader-smoke.sh: Standalone D017 dual-reader and human-FOAM
# vertical-slice acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Standalone D017 dual-reader and human-FOAM vertical-slice acceptance.
# Run after building the development toolchain; deliberately not wired into
# mandatory build gates until verified on the development host.
set -eu

: "${ALDORROOT:?set ALDORROOT to a freshly built Aldor root}"
readtool="$ALDORROOT/bin/foamread"
compiler="$ALDORROOT/bin/aldor"
testdir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
old="$testdir/backend-smoke-arithmetic.fm"
human="$testdir/backend-smoke-arithmetic-human.fm"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM

"$readtool" "$old" > "$tmp/legacy.fm"
"$readtool" "$human" > "$tmp/human.fm"
if ! cmp -s "$tmp/legacy.fm" "$tmp/human.fm"; then
    echo "FAIL: FOAM trees differ between canonical and human forms" >&2
    diff -u "$tmp/legacy.fm" "$tmp/human.fm" >&2 || true
    exit 1
fi

# Test both syntaxes with comments, leading whitespace, and a UTF-8 BOM.
{ printf '  \n; legacy FOAM comment\n'; cat "$old"; } > "$tmp/commented-old.fm"
{ printf '\357\273\277  \n# human FOAM comment\n'; cat "$human"; } > "$tmp/commented-human.fm"
"$readtool" "$tmp/commented-old.fm" > "$tmp/commented-old-out.fm"
"$readtool" "$tmp/commented-human.fm" > "$tmp/commented-human-out.fm"
cmp "$tmp/legacy.fm" "$tmp/commented-old-out.fm"
cmp "$tmp/human.fm" "$tmp/commented-human-out.fm"

# The optional builtin type is checked, not silently ignored.
sed 's/SIntTimes(SInt(6), SInt(7))/bcall.SIntTimes[SInt](SInt(6), SInt(7))/' \
    "$human" > "$tmp/typed-good.fm"
"$readtool" "$tmp/typed-good.fm" > "$tmp/typed-good-out.fm"
cmp "$tmp/human.fm" "$tmp/typed-good-out.fm"
sed 's/SIntTimes(SInt(6), SInt(7))/bcall.SIntTimes[Bool](SInt(6), SInt(7))/' \
    "$human" > "$tmp/typed-bad.fm"
if "$readtool" "$tmp/typed-bad.fm" > "$tmp/bad-output" 2> "$tmp/bad-error"; then
    echo "FAIL: accepted incorrect BCall return annotation" >&2
    exit 1
fi

# Actual FOAM interpretation, not merely textual conversion.
"$compiler" -Ginterp "$human"
echo "PASS: FOAM dual input dispatch, identical IR print, checked builtin type and interpreter"

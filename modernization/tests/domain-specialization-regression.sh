#!/usr/bin/env bash
# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
set -euo pipefail

ROOT="${1:?usage: domain-specialization-regression.sh ALDORROOT [source-root]}"
SRCROOT="${2:-$(cd "$(dirname "$0")/../.." && pwd)}"
WORK="$ROOT/testout/domain-specialization-regression"

export ALDORROOT="$ROOT"
export PATH="$ROOT/bin:$ROOT/toolbin:$PATH"
rm -rf "$WORK"
mkdir -p "$WORK"
cp "$SRCROOT/modernization/tests/domain-specialization-regression.as" "$WORK/test.as"
cd "$WORK"

aldor -Ffm -Q3 -y"$ROOT/lib" -laldor test.as >foam-compile.out 2>foam-compile.err
[ ! -s foam-compile.err ]
# FOAM's pretty printer may break between BCall and its selector. Count
# complete node heads rather than physical lines, retaining exact multiplicity.
python3 - test.fm <<'PYFOAM'
from collections import Counter
from pathlib import Path
import re
import sys

def counts(text):
    return Counter(re.findall(r'\(BCall\s+(SIntEQ|BIntEQ)(?=\s|\))', text))

expected = Counter(SIntEQ=1, BIntEQ=1)
controls = [
    ('(BCall SIntEQ x y) (BCall BIntEQ x y)', expected),
    ('(BCall\n SIntEQ x y) (BCall\n BIntEQ x y)', expected),
    ('(BCall SIntEQExtra x y)', Counter()),
    ('(BCall SIntEQ x y) (BCall SIntEQ x y)', Counter(SIntEQ=2)),
]
for text, wanted in controls:
    assert counts(text) == wanted, (text, counts(text), wanted)
actual = counts(Path(sys.argv[1]).read_text())
assert actual == expected, (actual, expected)
print('domain specialization: 4 counting controls PASS; SIntEQ=1 BIntEQ=1 PASS')
PYFOAM

# The FOAM assertions above are the regression: they prove that the two
# concrete instantiations resolve to distinct implementations.  Do not link
# this tiny standalone program here: libfoam and libfoamlib have a historical
# circular static-archive dependency whose link order is outside this test.

#!/usr/bin/env python3
# native-legacy-float-boundaries.py: Independent exact finite oracle for
# the actual native legacy float ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent exact finite oracle for the actual native legacy float ABI."""
import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shlex
import struct
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='native-legacy-float-', dir=scratch))
    results, commands = {}, []
    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)
    def run(name, command):
        argv = list(map(str, command))
        p = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=120)
        (out/(name+'.out')).write_text(p.stdout)
        (out/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, returncode=p.returncode))
        return p
    p = run('compile', [*shlex.split(os.environ.get('HOST_CC', 'cc')), '-std=c99',
            '-pedantic-errors', '-I'+str(root/'include'), '-c',
            src/'modernization/tests/guile-legacy-native.c', '-o', 'probe.o'])
    check('C99/compile', p.returncode == 0 and not p.stderr)
    p = run('link', [*shlex.split(os.environ.get('HOST_CXX', 'c++')), 'probe.o',
                    root/'lib/libfoam.a', '-lm', '-o', 'probe'])
    check('C99/link', p.returncode == 0 and not p.stderr)
    p = run('execute', [out/'probe'])
    check('C99/execute', p.returncode == 0 and not p.stderr)
    for line in p.stdout.splitlines():
        row = line.split()
        if row[0] not in ('F', 'R', 'T'):
            continue
        kind, width, bits = row[0], int(row[1]), int(row[2])
        x = struct.unpack('>f' if width == 32 else '>d', bits.to_bytes(width//8, 'big'))[0]
        exact = Fraction.from_float(x)
        if kind == 'F':
            remainder = float(exact - math.trunc(exact))
            expected = int.from_bytes(struct.pack('>f' if width == 32 else '>d', remainder), 'big')
        else:
            expected = math.trunc(exact)
            if kind == 'R':
                mode = int(row[3])
                expected = [expected, expected+(1 if exact > 0 else -1)*
                            int(abs(exact-expected) > Fraction(1, 2)),
                            math.ceil(exact), math.floor(exact), expected][mode]
        check('/'.join(row[:-1]), int(row[-1]) == expected)
    data = dict(results=results, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print(f'Native legacy float: {sum(x["passed"] for x in results.values())} PASS / '
          f'{sum(x["failed"] for x in results.values())} FAIL; artifacts: {out}')
    return int(any(x['failed'] for x in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
# sbcl-legacy-floats.py: Exact legacy float conversions on the production
# SBCL runtime.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact legacy float conversions on the production SBCL runtime."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='sbcl-legacy-floats-', dir=scratch))
    results, commands, checks = {}, [], []
    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=out, capture_output=True, timeout=120)
        (out/(label+'.out')).write_bytes(p.stdout)
        (out/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(out), exit=p.returncode))
        return p
    def record(label, ok, count=1):
        results[label] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0, incomplete=0)
    p = run('native-compile', [*cc_command(), '-std=c99', '-pedantic-errors',
        '-I'+str(root/'include'), '-c', src/'modernization/tests/guile-legacy-native.c', '-o', 'native.o'])
    record('native/compile', p.returncode == 0 and not p.stderr)
    p = run('native-link', [*cxx_command(), 'native.o', root/'lib/libfoam.a', '-lm', '-o', 'native'])
    record('native/link', p.returncode == 0 and not p.stderr)
    p = run('native-execute', [out/'native'])
    record('native/execute', p.returncode == 0 and not p.stderr)
    for line in p.stdout.decode().splitlines():
        row = line.split()
        if row[0] not in ('F', 'R', 'T'): continue
        kind, width, bits = row[0], int(row[1]), int(row[2])
        value = struct.unpack('>f' if width == 32 else '>d', bits.to_bytes(width//8, 'big'))[0]
        exact = Fraction.from_float(value)
        q = math.trunc(exact)
        prefix = 'SFlo' if width == 32 else 'DFlo'
        arg = '(|FoamBitsFloat'+str(width)+'| '+str(bits)+')'
        if kind == 'F':
            expected = int.from_bytes(struct.pack('>f' if width == 32 else '>d', float(exact-q)), 'big')
            call = '(|'+prefix+'Fraction| '+arg+')'
            test = '(and (= (length r) 1) (typep (car r) \''+('single' if width == 32 else 'double')+'-float) (= (|FoamFloat'+str(width)+'Bits| (car r)) '+str(expected)+'))'
        else:
            mode = int(row[3]) if kind == 'R' else 0
            expected = [q, q+(1 if exact > 0 else -1)*int(abs(exact-q) > Fraction(1,2)),
                        math.ceil(exact), math.floor(exact), q][mode]
            call = '(|'+prefix+('Round| '+arg+' '+str(mode) if kind == 'R' else 'Truncate| '+arg)+')'
            test = '(and (= (length r) 1) (integerp (car r)) (= (car r) '+str(expected)+'))'
        record('native/'+line.rsplit(' ', 1)[0], int(row[-1]) == expected)
        checks.append('(let ((r (multiple-value-list '+call+'))) (check '+test+'))')
    for width, prefix in [(32, 'SFlo'), (64, 'DFlo')]:
        arg = '1.75'+('f0' if width == 32 else 'd0')
        checks += [
            '(let ((i 0)) (check (and (= (|'+prefix+'Round| (progn (incf i) '+arg+') (progn (unless (= i 1) (error "order")) (incf i) 0)) 1) (= i 2))))',
            '(let ((i 0)) (check (and (= (|'+prefix+'Truncate| (progn (incf i) '+arg+')) 1) (= i 1))))',
            '(let ((i 0)) (check (and (= (|'+prefix+'Fraction| (progn (incf i) '+arg+')) 0.75) (= i 1))))']
        for op in ('Round', 'Truncate', 'Fraction'):
            for bits in ([0x7f800000, 0x7fc00000] if width == 32 else [0x7ff0000000000000, 0x7ff8000000000000]):
                call = '(|'+prefix+op+'| (|FoamBitsFloat'+str(width)+'| '+str(bits)+')'+(' 0' if op == 'Round' else '')+')'
                checks.append('(check (handler-case (progn '+call+' nil) (error (e) (search "non-finite conversion" (princ-to-string e)))))')
        checks.append('(check (handler-case (progn (|'+prefix+'Round| '+arg+' 5) nil) (error (e) (search "invalid rounding mode" (princ-to-string e)))))')
    fixture = out/'checks.lsp'
    fixture.write_text('(in-package "FOAM-USER")\n(let ((n 0)) (flet ((check (ok) (unless ok (error "legacy float assertion ~D" n)) (incf n)))\n'+
        '\n'.join(checks)+'\n(format t "LEGACY FLOAT PASS ~D~%" n)))\n')
    runtime = root/'lib/foam_l.lsp'
    for mode in ('source', 'compiled'):
        loader = ('(load '+json.dumps(sbcl_path(fixture))+')' if mode == 'source' else
            '(multiple-value-bind (file warnings failure) (compile-file '+json.dumps(sbcl_path(fixture))+
            ' :output-file '+json.dumps(sbcl_path(out/'checks.fasl'))+' :verbose nil :print nil) '
            '(when (or warnings failure) (error "compiled fixture diagnostics")) (load file))')
        driver = out/(mode+'.lsp')
        driver.write_text('(load '+json.dumps(sbcl_path(runtime))+')\n'+loader+'\n')
        p = run(mode, ['sbcl', '--dynamic-space-size', '4096', '--noinform', '--no-userinit', '--no-sysinit', '--script', sbcl_path(driver)])
        record(mode+'/actual-assertions', p.returncode == 0 and not p.stderr and
               p.stdout == ('LEGACY FLOAT PASS '+str(len(checks))+'\n').encode(), len(checks))
    encoded = json.dumps(dict(results=results, commands=commands, artifact_dir=str(out),
        runtime_sha256=hashlib.sha256(runtime.read_bytes()).hexdigest()), indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    failed = sum(row['failed'] for row in results.values())
    print('SBCL legacy float conversions: '+str(sum(row['passed'] for row in results.values()))+
          ' PASS / '+str(failed)+' FAIL; artifacts: '+str(out))
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())

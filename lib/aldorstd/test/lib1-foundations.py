#!/usr/bin/env python3
# lib1-foundations.py: LIB1 foundational contracts through installed
# archives and separate clients.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""LIB1 foundational contracts through installed archives and separate clients."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.root.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent
    env = dict(os.environ, ALDORROOT=str(root),
               PATH=os.pathsep.join([str(root/'bin'), str(root/'toolbin'),
                                     os.environ['PATH']]))
    rows, commands = [], []
    passed, failed = 0, 0

    def run(work, name, argv):
        result = subprocess.run(list(map(str, argv)), cwd=work, env=env,
                                capture_output=True, text=True, timeout=120)
        (work/(name+'.out')).write_text(result.stdout)
        (work/(name+'.err')).write_text(result.stderr)
        commands.append(dict(cwd=str(work), argv=list(map(str, argv)),
                             exit=result.returncode))
        if result.returncode or result.stderr:
            raise RuntimeError(name+' (exit '+str(result.returncode)+'): '+
                               result.stdout+result.stderr)
        return result.stdout

    for q in (0, 3):
        work = out/('Q'+str(q))
        work.mkdir(exist_ok=True)
        try:
            for name in ('lib1-foundation-generic.as', 'lib1-foundations.as'):
                shutil.copyfile(source/name, work/name)
            flags = [root/'bin/aldor', '-laldorstd', '-laxllib', '-Q'+str(q)]
            run(work, 'generic-compile', [*flags, '-Fao', '-Fo',
                                         'lib1-foundation-generic.as'])
            run(work, 'compile', [*flags, '-Fao', '-Fc', '-Ffm',
                                  '-Fx=foundations', 'lib1-foundations.as',
                                  'lib1-foundation-generic.o'])
            interp = work/'interpreter'
            interp.mkdir(exist_ok=True)
            for name in ('lib1-foundations.ao', 'lib1-foundation-generic.ao'):
                shutil.copyfile(work/name, interp/name)
            for mode, argv in (
                ('native', [work/'foundations']),
                ('interpreter', [*flags, '-Ginterp', 'lib1-foundations.ao']),
            ):
                stdout = run(interp if mode == 'interpreter' else work, mode, argv)
                match = re.fullmatch(r'LIB1 foundations PASS=(\d+) FAIL=0 SKIP=0\n', stdout)
                if not match:
                    raise RuntimeError(mode+': unexpected output '+repr(stdout))
                count = int(match[1])
                passed += count
                rows.append(dict(variant='Q'+str(q), mode=mode,
                                 status='OK', checks=count))
            shutil.copyfile(source/'lib1-pretend.as', work/'lib1-pretend.as')
            run(work, 'pretend-compile', [*flags, '-Fao', '-Fx=pretend-control', 'lib1-pretend.as'])
            shutil.copyfile(work/'lib1-pretend.ao', interp/'lib1-pretend.ao')
            for mode, cwd, argv in (
                ('native', work, [work/'pretend-control']),
                ('interpreter', interp, [*flags, '-Ginterp', 'lib1-pretend.ao']),
            ):
                stdout = run(cwd, 'pretend-'+mode, argv)
                if stdout != 'LIB1 Pretend PASS=7 FAIL=0 SKIP=0\n':
                    raise RuntimeError('Pretend contract: '+repr(stdout))
                passed += 7
                rows.append(dict(variant='Q'+str(q), mode='pretend-'+mode, status='OK', checks=7))

            (work/'undefined.as').write_text(
                '#include "aldorstd"\nimport from Integer, Partial Integer;\n'
                'x: Integer := retract(undefined@Partial(Integer));\n')
            run(work, 'negative-compile', [*flags, '-Fx=undefined', 'undefined.as'])
            stdout = run(work, 'negative-execute', [work/'undefined'])
            if stdout.splitlines() != ['cannot retract failed',
                    'Unhandled Exception: RuntimeError(??)', '(Aldor error) Halt']:
                raise RuntimeError('undefined retraction: '+repr(stdout))
            passed += 1
            rows.append(dict(variant='Q'+str(q), mode='undefined-error',
                             status='OK', checks=1))

            # Binary bytes include NUL and the high-bit values. The same
            # installed stdio hooks must work in native and interpreted code.
            (work/'bytes.bin').write_bytes(bytes(range(256)))
            shutil.copyfile(work/'bytes.bin', interp/'bytes.bin')
            (work/'byte-control.as').write_text(
                '#include "aldorstd"\nimport from Nat, StdByteSource;\n'
                's := open("bytes.bin");\ni: Nat := 0;\n'
                'while i < 256 repeat {\n'
                '    if byte! s ~= i then error "binary byte mismatch";\n'
                '    i := i + 1;\n}\nclose! s; close! s;\n'
                'print << "LIB1 bytes PASS=258 FAIL=0 SKIP=0" << newline;\n')
            run(work, 'byte-compile', [*flags, '-Fao', '-Fx=byte-control',
                                     'byte-control.as'])
            shutil.copyfile(work/'byte-control.ao', interp/'byte-control.ao')
            for mode, cwd, argv in (
                ('native', work, [work/'byte-control']),
                ('interpreter', interp, [*flags, '-Ginterp', 'byte-control.ao']),
            ):
                stdout = run(cwd, 'bytes-'+mode, argv)
                if stdout != 'LIB1 bytes PASS=258 FAIL=0 SKIP=0\n':
                    raise RuntimeError('binary bytes: '+repr(stdout))
                passed += 258
                rows.append(dict(variant='Q'+str(q), mode='bytes-'+mode,
                                 status='OK', checks=258))

            negatives = [
                ('head(empty@List(Integer))', 'List: head of empty list'),
                ('tail(empty@List(Integer))', 'List: tail of empty list'),
                ('s := open("missing-byte-input");', 'Byte source: cannot open input'),
                ('s := open("bytes.bin"); t := s; close! t; byte! s;',
                 'Byte source: closed'),
                ('s := open("empty.bin"); byte! s;',
                 'Byte source: end of input or read failure'),
            ]
            (work/'empty.bin').write_bytes(b'')
            for i, (expression, diagnostic) in enumerate(negatives):
                name = 'invalid'+str(i)
                (work/(name+'.as')).write_text(
                    '#include "aldorstd"\nimport from Integer, List Integer, '
                    'StdByteSource;\n'+expression+';\n')
                run(work, name+'-compile', [*flags, '-Fx='+name, name+'.as'])
                stdout = run(work, name+'-execute', [work/name])
                if stdout.splitlines() != [diagnostic,
                        'Unhandled Exception: RuntimeError(??)', '(Aldor error) Halt']:
                    raise RuntimeError(name+': '+repr(stdout))
                passed += 1
                rows.append(dict(variant='Q'+str(q), mode=name+'-error',
                                 status='OK', checks=1))

            cc = os.environ.get('HOST_CC', os.environ.get('CC', 'cc'))
            run(work, 'gc-control-compile', [cc, '-std=c99', '-O2',
                '-I'+str(root/'include'), '-c', source/'installed-control.c',
                '-o', 'control.o'])
            shutil.copyfile(source/'lib1-foundation-gc.as', work/'lib1-foundation-gc.as')
            run(work, 'gc-compile', [*flags, '-Fx=gc-control',
                                   'lib1-foundation-gc.as', 'control.o'])
            stdout = run(work, 'gc-execute', [work/'gc-control'])
            if stdout != 'LIB1 GC PASS=3 FAIL=0 SKIP=0\n':
                raise RuntimeError('GC retention: '+repr(stdout))
            passed += 3
            rows.append(dict(variant='Q'+str(q), mode='gc-retention',
                             status='OK', checks=3))
        except Exception as error:
            failed += 1
            rows.append(dict(variant='Q'+str(q), status='ERROR', error=str(error)))
            print('FAIL LIB1 foundations Q'+str(q)+': '+str(error), flush=True)

    result = dict(passCount=passed, failCount=failed, skipCount=0,
                  rows=rows, commands=commands)
    (out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    print(f'LIB1 foundations: PASS={passed} FAIL={failed} SKIP=0; {out}', flush=True)
    return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())

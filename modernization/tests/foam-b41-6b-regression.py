#!/usr/bin/env python3
# foam-b41-6b-regression.py: B41.6b — Runtime Acceptance and Whole-FOAM
# Transition Preparation.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6b — Runtime Acceptance and Whole-FOAM Transition Preparation.

Exercise CSE directly (not hidden by new-scalar exclusions), delayed category
captures, and actual Float output against an independent digit-grouping oracle.
Every execution checks output: the interpreter can report Halt with exit zero.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    ap.add_argument('--cse-only', action='store_true', help='Run the inexpensive direct CSE regressions')
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.6b-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
               PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL '+name, flush=True)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                               text=True, timeout=180)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, so, se = 125, '', repr(e)
        (work/(name+'.out')).write_text(so)
        (work/(name+'.err')).write_text(se)
        commands.append(dict(argv=argv, cwd=str(work), exit=rc))
        return rc, so, se

    cxx = shlex.split(os.getenv('HOST_CXX', '/usr/bin/clang++'))
    rc, _, _ = run('cse-build', cxx+['-std=c++20', '-O2',
        '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
        tests/'foam-b41-6b-cse.cpp', root/'lib/libascomp.a', '-lm', '-lz',
        '-o', out/'cse'])
    check('cse/driver-build', rc==0)
    if rc==0:
        # Each input is evaluated before and after the actual isolated pass.
        # The second control assigns the same value through either edge.
        original = (tests/'foam-b41-6b-cse-redefinition.fm').read_text()
        controls = {
            'conditional-decrement': original,
            'idempotent-assignment': original.replace(
                '(Label 0) (Set (Loc 0) (BCall SIntPrev (Loc 0)))',
                '(Label 0) (Set (Loc 0) (Loc 0))').replace('(SInt 17)', '(SInt 18)')
        }
        for case, text in controls.items():
            w = out/case
            w.mkdir()
            (w/'input.fm').write_text(text)
            rc, _, _ = run('rewrite', [out/'cse', 'input.fm', 'smoke.fm'], w)
            check('cse/'+case+'/audit', rc==0)
            if rc:
                continue
            for name in ('input.fm', 'smoke.fm'):
                execution = w/(Path(name).stem+'-execution')
                execution.mkdir()
                shutil.copyfile(w/name, execution/'smoke.fm')
                rc, so, se = run(name, [root/'bin/aldor', '-Q0', '-Ginterp',
                                       '-laxllib', 'smoke.fm'], execution)
                check('cse/'+case+'/'+name, rc==0 and not so.strip() and not se.strip())
            # A repeated pass must preserve the computation and valid IR.
            rc, _, _ = run('rewrite-again', [out/'cse', 'smoke.fm', 'twice.fm'], w)
            check('cse/'+case+'/repeat-audit', rc==0)
            if rc==0:
                execution = w/'repeat-execution'
                execution.mkdir()
                shutil.copyfile(w/'twice.fm', execution/'smoke.fm')
                rc, so, se = run('twice', [root/'bin/aldor', '-Q0', '-Ginterp',
                                         '-laxllib', 'smoke.fm'], execution)
                check('cse/'+case+'/repeat-execution', rc==0 and not so.strip() and not se.strip())

        dead = out/'unreachable-input'
        dead.mkdir()
        shutil.copyfile(tests/'foam-cse-unreachable.fm', dead/'input.fm')
        products = []
        for poison in (0, 1):
            product = dead/('poison-'+str(poison)+'.fm')
            rc, so, se = run('poison-'+str(poison),
                            [out/'cse', dead/'input.fm', product, str(poison)], dead)
            check('cse/unreachable/poison-'+str(poison), rc==0 and not so and not se)
            if rc==0:
                products.append(product.read_bytes())
                execution = dead/('execute-'+str(poison))
                execution.mkdir()
                shutil.copyfile(product, execution/'smoke.fm')
                rc, so, se = run('execute', [root/'bin/aldor', '-Q0', '-Ginterp',
                                             '-laxllib', 'smoke.fm'], execution)
                check('cse/unreachable/execute-'+str(poison), rc==0 and not so and not se)
        check('cse/unreachable/independent-of-input', len(products)==2 and products[0]==products[1])

    # Integer-valued Float literals below 2**48 are represented exactly. Fixed
    # output must preserve every decimal digit; spacing groups from the right.
    values = [0, 1, 12345, 1234567890, 40000000000, 1234567890123,
              97687346583458]
    source = ['#include "axllib"',
              'import from Float, String, TextWriter, SingleInteger, Integer;',
              'outputFixed(-1);']
    expected = []
    for spacing in (0, 1, 2, 3, 10):
        source.append(f'outputSpacing({spacing});')
        for value in values:
            source.append(f'print << "[" << ({value}.0)@Float << "]" << newline;')
            digits = str(value)
            if spacing:
                groups = []
                while digits:
                    groups.append(digits[-spacing:])
                    digits = digits[:-spacing]
                digits = ' '.join(reversed(groups))
            expected.append('['+digits+'.0]')

    for q in (() if a.cse_only else (0, 3)):
        for modern in (False, True):
            label = f'Q{q}-'+('modern' if modern else 'historical')
            flags = [f'-Q{q}', '-Qscalar-emit' if modern else '-Qno-scalar-emit',
                     '-Qcfold-new', '-Qpeep-new']
            for case in ('format', 'category'):
                w = out/(case+'-'+label)
                w.mkdir()
                if case=='format':
                    (w/'smoke.as').write_text('\n'.join(source)+'\n')
                    want = expected
                else:
                    shutil.copyfile(tests/'foam-b41-6b-category-where.as', w/'smoke.as')
                    want = ['4 9']
                rc, _, _ = run('compile', [root/'bin/aldor', *flags,
                    '-laxllib', '-Fao', '-Ffm=generated.fm', '-Fx=native', 'smoke.as'], w)
                check(case+'/'+label+'/compile', rc==0)
                if rc:
                    continue
                for name, cmd in [('native', [w/'native']),
                    ('interpreter', [root/'bin/aldor', *flags, '-Ginterp', '-laxllib', 'smoke.ao'])]:
                    rc, so, se = run(name, cmd, w)
                    check(case+'/'+label+'/'+name, rc==0 and so.splitlines()==want and not se.strip())

    report = dict(step='B41.6b', artifact_dir=str(out), results=results, commands=commands)
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(x[k] for x in results.values()) for k in ('passed', 'failed', 'skipped')}
    print(json.dumps(totals)); print('Artifacts: '+str(out))
    return int(totals['failed']!=0)


if __name__=='__main__':
    raise SystemExit(main())

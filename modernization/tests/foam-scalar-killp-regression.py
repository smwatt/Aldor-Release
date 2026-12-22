#!/usr/bin/env python3
# foam-scalar-killp-regression.py: Explicit optional pointer-killing
# acceptance for stateful scalar FOAM.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Explicit optional pointer-killing acceptance for stateful scalar FOAM.

This invokes -Qkillp on native C generation as well as interpreter controls;
ordinary Q3 acceptance alone does not certify this optional lowering path.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests = src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='scalar-killp-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root))
    results, commands = {}, []
    fingerprint = hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=0 if ok else 1, skipped=0)

    def run(label, argv, work):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as exc:
            p = subprocess.CompletedProcess(argv, 125, '', repr(exc))
        (work/(label+'.out')).write_text(p.stdout)
        (work/(label+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), returncode=p.returncode))
        return p

    fixtures = [('foam-scalar-order.fm', 2), ('foamc-selector-calls.fm', 4),
                ('foam-scalar-multi-calls.fm', 5), ('foam-scalar-float-calls.fm', 13),
                ('foam-raw-record.fm', 2), ('foam-trailing-array.fm', 2),
                ('foam-trailing-array-reference.fm', 2),
                ('foam-trailing-array-call-reference.fm', 2)]
    for fixture, assertions in fixtures:
        for q in (0, 3):
            for kill in (False, True):
                name = Path(fixture).stem+f'-Q{q}-'+('killp' if kill else 'control')
                work = out/name
                work.mkdir()
                shutil.copyfile(tests/fixture, work/'smoke.fm')
                flags = [f'-Q{q}', '-Qkillp' if kill else '-Qno-killp']
                p = run('interpreter', [root/'bin/aldor', *flags, '-Ginterp', 'smoke.fm'], work)
                check(name+'/interpreter', p.returncode == 0 and
                      'Unhandled Exception' not in p.stdout+p.stderr and
                      'Program fault' not in p.stdout+p.stderr, assertions)
                p = run('generate', [root/'bin/aldor', *flags, '-Fc', 'smoke.fm'], work)
                check(name+'/generation', p.returncode == 0)
                if p.returncode:
                    continue
                code = (work/'smoke.c').read_text()
                closure = re.search(r'extern FiClos (G_\w+_smoke);', code)
                init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
                check(name+'/driver-symbols', bool(closure and init))
                if not (closure and init):
                    continue
                (work/'driver.c').write_text('#include "smoke.c"\nint main(void){'
                    'FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+init[1]+'();'
                    'fiVoidBlock(ok,exn,((void (*)(FiEnv))'+closure[1]+'->prog->fun)('
                    +closure[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n')
                p = run('compile', shlex.split(os.environ.get('HOST_CC', 'cc'))+
                        ['-std=c99', '-pedantic-errors', '-I'+str(root/'include'),
                         '-c', 'driver.c', '-o', 'driver.o'], work)
                check(name+'/C99-compile', p.returncode == 0)
                if p.returncode:
                    continue
                p = run('link', shlex.split(os.environ.get('HOST_CXX', 'c++'))+
                        ['driver.o', root/'lib/libaxllib.a', root/'lib/libfoam.a',
                         root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], work)
                check(name+'/link', p.returncode == 0)
                if p.returncode:
                    continue
                p = run('execute', [work/'driver'], work)
                check(name+'/native-execution', p.returncode == 0, assertions)
    check('compiler-stable', fingerprint == hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    totals = {k: sum(r[v] for r in results.values()) for k,v in
              [('PASS','passed'), ('FAIL','failed'), ('SKIP','skipped')]}
    totals['INCOMPLETE'] = 0
    report = dict(results=results, commands=commands, totals=totals,
                  compiler_sha256=fingerprint, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Scalar killp: '+' '.join(f'{k}={v}' for k,v in totals.items()))
    print('Artifacts: '+str(out))
    return int(bool(totals['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())

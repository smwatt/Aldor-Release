#!/usr/bin/env python3
# foam-b41-6c-regression.py: B41.6c — Runtime C Optimization Adoption and
# Acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6c — Runtime C Optimization Adoption and Acceptance.

Keep runtime FOAM semantics separate from downstream C optimization. Audit the
actual installed object and compare all three pre-C artifacts under both modes.
The earlier runtime correctness assertions execute unchanged as a child gate.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from native_test_toolchain import source_calling_flag
import shutil
import subprocess
import sys
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.6c-', dir=scratch))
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
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=180)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, so, se = 125, b'', repr(e).encode()
        (work/(name+'.out')).write_bytes(so)
        (work/(name+'.err')).write_bytes(se)
        commands.append(dict(argv=argv, cwd=str(work), exit=rc))
        return rc, so, se

    # Reuse, rather than duplicate or weaken, B41.6b's actual execution oracles.
    child = out/'B41.6b.json'
    child_env = env.copy()
    child_env['ALDOR_PRIMITIVE_RESULT_FILE'] = str(child)
    argv = [sys.executable, str(src/'modernization/tests/foam-b41-6b-regression.py'),
            str(root), str(src)]
    p = subprocess.run(argv, cwd=out, env=child_env, capture_output=True)
    (out/'B41.6b.out').write_bytes(p.stdout)
    (out/'B41.6b.err').write_bytes(p.stderr)
    commands.append(dict(argv=argv, cwd=str(out), exit=p.returncode))
    check('B41.6b/runner', p.returncode==0 and child.exists() and bool(json.loads(child.read_text()).get('results')))
    if child.exists():
        for name, result in json.loads(child.read_text())['results'].items():
            results['B41.6b/'+name] = result

    # Inspect production runtime.o, not an independently optimized assembly dump.
    ar, nm = shutil.which('ar'), shutil.which('nm')
    if ar and nm:
        rc, obj, _ = run('production-runtime-ar',
                          [ar, 'p', root/'lib/libfoam.a', 'runtime.o'])
        check('runtime/production-object', rc==0 and bool(obj))
        if rc==0 and obj:
            (out/'production-runtime.o').write_bytes(obj)
            rc, symbols, _ = run('production-runtime-nm', [nm, out/'production-runtime.o'])
            check('runtime/symbols', rc==0)
            if rc==0:
                names = [line.split()[-1].lstrip('_').split('.')[0]
                         for line in symbols.decode(errors='replace').splitlines() if line.split()]
                for helper in ('fiBitsToSInt', 'foamc_Nat64_LT', 'foamc_Bits32_EQ'):
                    check('runtime/no-outlined-'+helper, helper not in names)
    else:
        results['runtime/production-object'] = dict(passed=0, failed=0, skipped=1,
            reason='Native archive/symbol inspection needs ar and nm')

    spec = importlib.util.spec_from_file_location('runtime_no_gets',
                        src/'aldor/lib/libfoam/runtime-no-gets.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    calling = source_calling_flag()
    compiled = {}
    for mode in ('no-cc', 'cc'):
        work = out/mode
        work.mkdir()
        rc, _, _ = run('generate', [root/'bin/aldor', '-Q3', '-Qinline-all', '-Q'+mode,
            '-Csmax=0', '-Cargs=-g', '-W', 'runtime', '-W', 'check',
            '-M', 'no-ALDOR_W_OverRideLibraryFile', calling,
            '-Qscalar-emit', '-Qcfold-new', '-Qpeep-new', '-Fao', '-Fc', '-Ffm',
            src/'aldor/lib/libfoam/runtime.as'], work)
        check(mode+'/generate', rc==0)
        if rc:
            continue
        compiled[mode] = work
        foam, code = (work/'runtime.fm').read_text(), (work/'runtime.c').read_text()
        check(mode+'/no-recursive-gets', not audit.audit(foam, code))
    if len(compiled)==2:
        for ext in ('fm', 'ao', 'c'):
            check('artifact-identical/'+ext,
                (compiled['cc']/('runtime.'+ext)).read_bytes()==
                (compiled['no-cc']/('runtime.'+ext)).read_bytes())

    report = dict(step='B41.6c', artifact_dir=str(out), results=results, commands=commands)
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(x.get(k, 0) for x in results.values()) for k in ('passed', 'failed', 'skipped')}
    print(json.dumps(totals)); print('Artifacts: '+str(out))
    return int(totals['failed']!=0)


if __name__=='__main__':
    raise SystemExit(main())

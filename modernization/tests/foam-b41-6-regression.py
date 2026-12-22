#!/usr/bin/env python3
# foam-b41-6-regression.py: B41.6 — Aldor Runtime and Bootstrap Transition:
# installed core clients.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6 — Aldor Runtime and Bootstrap Transition: installed core clients.

This bounded gate does not certify a complete runtime bootstrap. In particular,
it does not substitute the AxlLib Machine interface for the core one.
"""
import argparse
import json
import os
import re
import shlex
import shutil
from pathlib import Path
from native_test_toolchain import source_calling_flag
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='B41.6-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PYTHONDONTWRITEBYTECODE='1',
               PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []

    def check(name, ok):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL '+name, flush=True)

    def run(name, argv, work):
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
        return rc, so

    for library in ('foamlib', 'axllib'):
      for q in (0, 3):
        for scalar in ('historical', 'modern'):
            key = f'{library}-Q{q}-{scalar}'
            work = out/key
            work.mkdir()
            source = (src/'modernization/tests/foam-b41-6-runtime.as').read_text()
            (work/'smoke.as').write_text(source.replace('"foamlib.as"', '"'+library+'.as"'))
            flags = [f'-Q{q}', source_calling_flag(), '-Qcfold-new', '-Qpeep-new',
                     '-Qscalar-emit' if scalar=='modern' else '-Qno-scalar-emit']
            rc, _ = run('compile', [root/'bin/aldor', *flags, '-Fao', '-Ffm=generated.fm',
                                   '-Fx=native', '-l'+library, '-laxllib', 'smoke.as'], work)
            check(key+'/compile', rc==0)
            if rc:
                continue
            if q==3:
                foam = (work/'generated.fm').read_text()
                for op in ('Nat64_Add', 'Nat64_Sub', 'Nat64_LT'):
                    check(key+'/modern-'+op, bool(re.search(r'\bBCall\s+'+op+r'\b', foam)))
            for mode, cmd in [('native', [work/'native']),
                              ('interpreter', [root/'bin/aldor', *flags, '-Ginterp',
                                               '-l'+library, '-laxllib', 'smoke.ao'])]:
                rc, so = run(mode, cmd, work)
                check(key+'/'+mode, rc==0 and so.strip()=='B41.6 RUNTIME PASS')
            gcc = shlex.split(os.getenv('HOST_GCC', '/opt/local/bin/gcc-mp-14'))
            if not shutil.which(gcc[0]):
                results[key+'/GCC'] = dict(passed=0, failed=0, skipped=1,
                                          reason='Optional GCC C99 control unavailable')
                continue
            rc, _ = run('gcc-generate', [root/'bin/aldor', *flags, '-Qno-musttail',
                                        '-Fc=generated.c', 'smoke.ao'], work)
            check(key+'/GCC-generation', rc==0)
            if rc:
                continue
            code = (work/'generated.c').read_text()
            closure = re.search(r'extern FiClos (G_\w+_smoke);', code)
            if not closure:
                check(key+'/GCC-entry', False)
                continue
            g = closure[1]
            (work/'driver.c').write_text('#include "generated.c"\nint main(void){FiBool ok=0;'
                'FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,'
                '((void(*)(FiEnv))'+g+'->prog->fun)('+g+'->env));return ok?0:1;}\n')
            rep = '2' if os.getenv('ALDOR_BOX_REP')=='NanBox' else '1'
            rc, _ = run('gcc-compile', gcc+['-std=c99', '-O2', '-DFOAM_BOX_REP='+rep,
                        '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'gcc.o'], work)
            check(key+'/GCC-compile', rc==0)
            if rc:
                continue
            libraries = ['libfoamlib.a', 'libaxllib.a'] if library=='foamlib' else ['libaxllib.a', 'libfoamlib.a']
            rc, _ = run('gcc-link', [os.getenv('HOST_CXX', '/usr/bin/clang++'), 'gcc.o',
                *[root/'lib'/name for name in libraries], root/'lib/libfoam.a',
                '-lm', '-o', 'gcc-native'], work)
            check(key+'/GCC-link', rc==0)
            if rc==0:
                rc, so = run('gcc-execute', [work/'gcc-native'], work)
                check(key+'/GCC-execute', rc==0 and so.strip()=='B41.6 RUNTIME PASS')
    for q in (0, 3):
        work = out/f'discarded-format-Q{q}'
        work.mkdir()
        source = (src/'modernization/tests/foam-b41-6-discarded-format.fm').read_text()
        for label, text, expected in [('effects', source, None),
                                      ('negative-size', source.replace('(SInt 8)', '(SInt -1)'),
                                       'invalid raw record field size')]:
            (work/'smoke.fm').write_text(text)
            rc, _ = run(label, [root/'bin/aldor', f'-Q{q}', '-Ginterp', '-lfoamlib',
                                '-laxllib', 'smoke.fm'], work)
            diagnostics = (work/(label+'.out')).read_text()+(work/(label+'.err')).read_text()
            check(f'discarded-format-Q{q}/'+label,
                  rc==0 if expected is None else rc!=0 and expected in diagnostics)
    # Migrated source libraries can leave valid loads in statement position.
    # Require the existing evaluator, including its typed-index checks, to run.
    for q in (0, 3):
        work = out/f'discarded-array-Q{q}'
        work.mkdir()
        source = (src/'modernization/tests/foam-b41-6-discarded-array.fm').read_text()
        for label, text, expected in [
            ('effects', source, None),
            ('overflow', source.replace(
                '(CCall SInt (Clos (Env 0) (Const 1)))',
                '(Bits128 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1)'),
             'fixed-Bits index exceeds interpreter index range')]:
            (work/'smoke.fm').write_text(text)
            rc, _ = run(label, [root/'bin/aldor', f'-Q{q}', '-Ginterp', 'smoke.fm'], work)
            diagnostics = (work/(label+'.out')).read_text()+(work/(label+'.err')).read_text()
            check(f'discarded-array-Q{q}/{label}',
                  (rc!=0 and expected in diagnostics) if expected else
                  rc==0 and not diagnostics.strip())
    # A modern world must also resolve scalar kernels with the GMP runtime.
    archive = root/'lib/libfoam-gmp.a'
    if archive.exists():
        work = out/'GMP-kernel'
        work.mkdir()
        (work/'probe.c').write_text('#include "foamc_core.h"\n'
            'int main(void){foamc_bits128 x=foamc_make(17,29);'
            'return x.lo==17 && x.hi==29 ? 0 : 1;}\n')
        cc = shlex.split(os.getenv('HOST_CC', '/usr/bin/clang'))
        rc, _ = run('link', cc+['-std=c99', '-O2', '-I'+str(root/'include'),
                               'probe.c', archive, '-lm', '-o', 'native'], work)
        check('GMP-kernel/link', rc==0)
        if rc==0:
            rc, _ = run('execute', [work/'native'], work)
            check('GMP-kernel/execute', rc==0)
    else:
        results['GMP-kernel'] = dict(passed=0, failed=0, skipped=1,
                                     reason='Optional GMP runtime archive absent')
    # Arithmetic control; the exact corpus input below is the regression.
    if (root/'lib/libaxldem.al').exists():
        work = out/'category-arithmetic-control'
        work.mkdir()
        (work/'smoke.as').write_text(
            (src/'modernization/tests/foam-b41-6-category.as').read_text())
        rc, _ = run('compile', [root/'bin/aldor', '-Q3', source_calling_flag(),
                    '-Qscalar-emit', '-Qcfold-new', '-Qpeep-new', '-laxldem',
                    '-laxllib', '-Fx=native', 'smoke.as'], work)
        check('category-arithmetic-control/compile', rc==0)
        if rc==0:
            rc, so = run('execute', [work/'native'], work)
            check('category-arithmetic-control/execute',
                  rc==0 and so.strip().endswith('B41.6 CATEGORY PASS'))
        # Preserve the original corpus input and exercise both optimizer levels.
        # Q3 can avoid the failing lookup; that does not validate the builder.
        for q in (0, 3):
            work = out/f'category-cold-Q{q}'
            work.mkdir()
            (work/'type6.as').write_bytes((src/'lib/axllib/test/type6.as').read_bytes())
            rc, _ = run('compile', [root/'bin/aldor', f'-Q{q}', source_calling_flag(),
                        '-Qscalar-emit', '-Qcfold-new', '-Qpeep-new', '-laxldem',
                        '-laxllib', '-Fao', '-Fx=native', 'type6.as'], work)
            check(f'category-cold-Q{q}/compile', rc==0)
            if rc==0:
                expected = '\n'.join(line for line in
                    (src/'lib/axllib/testout/type6.out').read_text().splitlines()
                    if line.startswith(('four    = ', 'sixteen = ')))+'\n'
                rc, so = run('execute', [work/'native'], work)
                check(f'category-cold-Q{q}/execute', rc==0 and so==expected)
                rc, so = run('interpreter', [root/'bin/aldor', f'-Q{q}',
                            source_calling_flag(), '-Qscalar-emit', '-Qcfold-new',
                            '-Qpeep-new', '-Ginterp', '-laxldem', '-laxllib',
                            'type6.ao'], work)
                check(f'category-cold-Q{q}/interpreter', rc==0 and so==expected)

    else:
        results['category-bootstrap'] = dict(passed=0, failed=0, skipped=1,
                                             reason='AxlDem archive absent')
    report = dict(step='B41.6', artifact_dir=str(out), results=results, commands=commands)
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(x[k] for x in results.values()) for k in ('passed', 'failed', 'skipped')}
    print(json.dumps(totals))
    print('Artifacts: '+str(out))
    return int(totals['failed']!=0)


if __name__=='__main__':
    raise SystemExit(main())

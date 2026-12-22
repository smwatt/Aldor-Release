#!/usr/bin/env python3
# c-musttail-spill-storage.py: D095 caller-managed spill policy, failure
# paths and representation controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D095 caller-managed spill policy, failure paths and representation controls."""
# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('distro', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    root, distro = args.root.resolve(), args.distro.resolve()
    if args.out:
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
        out = Path(tempfile.mkdtemp(prefix='caller-spill-', dir=scratch))
    src, fixtures = distro/'aldor/src', distro/'modernization/tests'
    cc, cxx = os.environ.get('HOST_CC', '/usr/bin/clang'), os.environ.get('HOST_CXX', '/usr/bin/clang++')
    env = dict(os.environ, ALDORROOT=str(root))
    results, commands = {}, []

    def check(name, ok, passed=1):
        results[name] = dict(passed=passed if ok else 0, failed=0 if ok else 1,
                             skipped=0, incomplete=0)
        print(name + ': ' + ('PASS' if ok else 'FAIL'), flush=True)

    def run(label, argv, timeout=120):
        argv = list(map(str, argv))
        start = time.monotonic()
        try:
            # Preserve the child's shared 360 s allowance and the measured
            # Intel macOS allowance; all other commands keep their own limit.
            if (label == 'return-publication' and sys.platform == 'darwin'
                    and os.uname().machine == 'x86_64'):
                timeout = 600
            p = run_bounded(argv, cwd=out, env=env, timeout=timeout)
            rc, so, se = p.returncode, p.stdout, p.stderr
        except Exception as error:
            rc = 124 if isinstance(error, subprocess.TimeoutExpired) else 125
            so = getattr(error, 'output', None) or b''
            se = getattr(error, 'stderr', None) or str(error).encode()
            if rc == 124:
                results[label+'/timeout'] = dict(passed=0, failed=0, skipped=0, incomplete=1)
        (out/(label+'.out')).write_bytes(so)
        (out/(label+'.err')).write_bytes(se)
        commands.append(dict(argv=argv, cwd=str(out), exit=rc,
                             seconds=time.monotonic()-start))
        return rc, so.decode(errors='replace'), se.decode(errors='replace')

    library = [root/'lib/libfoam.a', '-lm']
    original = (src/'foam_c.cpp').read_text()

    def finish():
        totals = {key:sum(row[field] for row in results.values()) for key, field in
                  [('PASS','passed'), ('FAIL','failed'), ('SKIP','skipped'), ('INCOMPLETE','incomplete')]}
        report = dict(results=results, totals=totals, commands=commands, artifact_dir=str(out),
                      phase='caller preparation, static return publication, cold bridge and canonical layouts',
                      runtime_source_sha256=hashlib.sha256(original.encode()).hexdigest(),
                      compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
        (out/'results.json').write_text(json.dumps(report, indent=2)+'\n')
        print('Caller-managed spill storage: '+ ' '.join(f'{key}={value}' for key,value in totals.items()))
        print('Artifacts: '+str(out))
        return int(totals['FAIL'] != 0 or totals['INCOMPLETE'] != 0)

    present = 'fiMustTailPrepareExtraBuffer(unsigned long words)' in original
    check('runtime/caller-policy-API-present', present)
    if not present:
        return finish()  # Pre-feature source must fail visibly and structurally.

    # A replacement runtime must match the installed Box representation;
    # otherwise a NanBox embedding pulls the archive's second foam_c.o.
    rc, symbols, _ = run('runtime-symbols', ['nm', '-g', root/'lib/libfoam.a'])
    representations = set(re.findall(r'(?m)^[0-9a-fA-F]+ T _?fiBoxBits32_(LoBox|NanBoxU48)$', symbols))
    check('runtime/Box-representation-detected', rc == 0 and len(representations) == 1)
    if rc or len(representations) != 1:
        return finish()
    box_flag = '-DFOAM_BOX_REP=' + ('1' if 'LoBox' in representations else '2')
    cpp = [cxx, '-std=c++20', '-O2', '-DNDEBUG', '-DFOAM_RTS', box_flag,
           '-I'+str(src), '-I'+str(root/'include'), '-c']
    c99 = [cc, '-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
           '-O2', '-D_POSIX_C_SOURCE=200809L', box_flag,
           '-I'+str(src), '-I'+str(root/'include')]

    def runtime(label, source, instrumented):
        target = out/(label+'.o')
        rc, _, _ = run(label+'-compile', cpp + (['-DALDOR_SPILL_TESTING'] if instrumented else []) +
                       [source, '-o', target])
        check(label+'/C++20-build', rc == 0)
        return target if rc == 0 else None

    obj = runtime('instrumented-runtime', src/'foam_c.cpp', True)
    instrumented_object = obj
    if obj:
        for name, fixture, instrument in [('policy', 'c-musttail-spill-policy.c', False),
                                           ('manager', 'c-musttail-spill-manager.c', True)]:
            exe = out/name
            rc, _, _ = run(name+'-link', c99 + (['-DALDOR_SPILL_TESTING', '-pthread'] if instrument else []) +
                           [fixtures/fixture, obj] + library + ['-o', exe])
            check(name+'/strict-C99-build', rc == 0)
            if rc:
                continue
            rc, so, _ = run(name, [exe])
            found = re.search(r'Spill (?:policy|manager): (\d+) PASS / (\d+) FAIL / (\d+) SKIP', so)
            check(name+'/executed-values', rc == 0 and found is not None and found.group(2, 3) == ('0', '0'),
                  int(found[1]) if found else 1)
            if name == 'manager':
                rc, so, _ = run('unsafe-publication', [exe, '--no-restore-mutant'])
                check('unsafe-publication/rejected-before-invalid-write',
                      rc == 42 and 'unsafe publication rejected' in so)

    # Deliberately wrong source copies test the assertions, without editing the
    # production file. A compiler/link failure is not mutation detection.
    def mutate(name, pattern, replacement):
        matches = list(re.finditer(pattern, original))
        check(name+'/one-intended-source-match', len(matches) == 1)
        if len(matches) != 1:
            return None
        source, count = re.subn(pattern, replacement, original)
        check(name+'/source-changed', count == 1 and source != original)
        assert count == 1 and source != original
        return source

    mutations = {
        'H-minus-one': (mutate('H-minus-one',
            r'\bFI_GENERIC_SPILL_SHRINK_INTERVAL\s*-\s*1\b',
            'FI_GENERIC_SPILL_SHRINK_INTERVAL - 2'), 'H-minus-one: FAIL'),
        'fixed-reset': (mutate('fixed-reset',
            r'\bif\s*\(\s*words\s*<=\s*FI_GENERIC_TRANSFER_WORDS\s*\)\s*return\s*;',
            'if (words <= FI_GENERIC_TRANSFER_WORDS) { fiMustTailExtraLowDemandCount = 0; return; }'),
            'fixed-calls-do-not-break-H: FAIL'),
        'growth-reset': (mutate('growth-reset',
            r'\bfiMustTailEnsureExceptionalBuffer\s*\(\s*words\s*\)\s*;\s*'
            r'fiMustTailExtraLowDemandCount\s*=\s*0\s*;',
            'fiMustTailEnsureExceptionalBuffer(words); /* deliberately omitted caller growth reset */'),
            'growth-resets-qualification: FAIL'),
    }
    for name, (source, marker) in mutations.items():
        if source is None:
            continue
        assert source != original
        path = out/(name+'.cpp')
        path.write_text(source)
        obj = runtime(name, path, True)
        if obj:
            exe = out/(name+'-mutant')
            rc, _, _ = run(name+'-link', c99 + ['-DALDOR_SPILL_TESTING', '-pthread',
                fixtures/'c-musttail-spill-manager.c', obj] + library + ['-o', exe])
            check(name+'/mutant-build', rc == 0)
            if rc == 0:
                rc, so, _ = run(name+'-mutant', [exe])
                check(name+'/assertions-reject-mutant', rc == 1 and marker in so)

    obj = runtime('production-runtime', src/'foam_c.cpp', False)
    if obj:
        rc, symbols, _ = run('production-symbols', ['/usr/bin/nm', '-a', obj])
        check('production/no-test-instrumentation', rc == 0 and 'SpillTest' not in symbols)

    layout = out/'layout.c'
    layout.write_text('#include <stddef.h>\n#include <stdio.h>\n#include "foam_c.h"\n'
        'int main(void) { printf("%zu %zu %zu %zu %zu %zu %zu %zu %zu %zu\\n",'
        'sizeof(FiWord), sizeof(FiThreadState), offsetof(FiThreadState,argBuffer),'
        'offsetof(FiThreadState,exceptionalBuffer), offsetof(FiThreadState,exceptionalCapacity),'
        'offsetof(FiThreadState,fluidStack), sizeof(struct _FiProg),'
        'offsetof(struct _FiProg,data), sizeof(struct _FiEnv), sizeof(struct _FiClos)); return 0; }\n')
    layouts = []
    for name, includes in [('baseline', [root/'include']), ('candidate', [src, root/'include'])]:
        exe = out/('layout-'+name)
        rc, _, _ = run('layout-'+name+'-compile', [cc, '-std=c99', '-pedantic-errors', box_flag] +
            ['-I'+str(p) for p in includes] + [layout, '-o', exe])
        check('layout/'+name+'/C99-build', rc == 0)
        if rc == 0:
            rc, so, _ = run('layout-'+name, [exe])
            check('layout/'+name+'/execute', rc == 0)
            layouts.append(so)
    check('layout/canonical-object-and-TLS-layouts-unchanged', len(layouts) == 2 and layouts[0] == layouts[1])
    if layouts and layouts[-1].split()[0] == '8':
        check('layout/accepted-LP64-snapshot', layouts[-1] == '8 880 0 800 808 832 32 24 24 16\n')

    # Reuse the established MFmt fixture builder, retaining its complete FOAM
    # result contract. The cold embedding case faulted before the pointer-slot
    # repair even though all its FOAM values were ordinary Word values.
    spec = importlib.util.spec_from_file_location('spill_result_fixture',
                        fixtures/'foam-interpreter-result-format.py')
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    (out/'smoke.fm').write_text(fixture.fixture(['Word']*201,
                    [str(i+1) for i in range(201)], 'Word').replace('SMOKE_BODY', ''))
    rc, _, _ = run('bridge-ao', [root/'bin/aldor', '-Qmusttail', '-Fao', 'smoke.fm'])
    check('bridge/FOAM-multi-result-build', rc == 0)
    built, _, _ = run('bridge-host-build', [cxx, '-std=c++20', box_flag,
        '-I'+str(root/'include'), '-I'+str(src), fixtures/'c-musttail-spill-bridge.cpp',
        root/'lib/libascomp.a', root/'lib/libfoam.a', '-lm', '-lz', '-o', out/'bridge-host'])
    check('bridge/embedding-build', built == 0)
    if rc == 0 and built == 0:
        rc, so, _ = run('bridge-cold-results', [out/'bridge-host', out/'smoke.ao'])
        check('bridge/201-results-after-cold-resize', rc == 0 and
              so == '201 bridge results captured correctly\n')
    if instrumented_object:
        child = out/'return-publication'
        # The child runs 24 cases and bounds each command separately.
        rc, _, _ = run('return-publication', [sys.executable,
            fixtures/'c-musttail-spill-return.py', root, distro,
            '--runtime-object', instrumented_object, '--out', child], timeout=360)
        if (child/'results.json').is_file():
            totals = json.loads((child/'results.json').read_text())['totals']
            results['return-publication'] = dict(passed=totals['PASS'],
                failed=totals['FAIL'] + int(rc != 0 and not totals['FAIL'] and not totals['INCOMPLETE']),
                skipped=totals['SKIP'], incomplete=totals['INCOMPLETE'])
        else:
            check('return-publication/completed-report', False)
    return finish()


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
# fortran-prototype-regression.py: Build43.4: strict C99 Fortran
# declarations and separately compiled ABI probes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build43.4: strict C99 Fortran declarations and separately compiled ABI probes."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from native_test_toolchain import CYGWIN, compiler_family


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='fortran-prototypes-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', PYTHONDONTWRITEBYTECODE='1')
    results, commands = {}, []

    def check(name, ok, reason=''):
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0, reason=reason)

    def run(name, argv, work):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=180)
        (work/(name+'.stdout')).write_bytes(p.stdout)
        (work/(name+'.stderr')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    gcc = shutil.which('gcc-mp-15') or shutil.which('gcc-15')
    if CYGWIN and not gcc and compiler_family(['gcc']) == 'GCC15':
        gcc = shutil.which('gcc')
    compilers = [('Clang', shutil.which('clang')), ('GCC15', gcc)]
    for host, cc in compilers:
        if not cc:
            check(host+'/available', False, 'Required strict C99 compiler unavailable')
            continue
        for abi in ['void', 'struct']:
            for mode, opts in [('Q0', ['-Q0']), ('Q3', ['-Q3']),
                               ('historical', ['-Q3', '-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])]:
                label = host+'/'+abi+'/'+mode
                work = out/host/abi/mode
                work.mkdir(parents=True)
                shutil.copy2(src/'modernization/tests/build43-4-fortran-prototypes.as', work/'smoke.as')
                flags = ['-std=c99', '-pedantic-errors', '-Werror=strict-prototypes', '-I'+str(root/'include')]
                p = run('probe', [cc, *flags, *(['-DABI_RETURN_STRUCT'] if abi == 'struct' else []),
                    '-c', src/'modernization/tests/build43-4-fortran-prototypes.c', '-o', 'probe.o'], work)
                check(label+'/independent-probe', p.returncode == 0 and not p.stderr)
                p = run('generate', [root/'bin/aldor', *opts, '-Qno-musttail', '-Nsys=fortran-cmplx-'+abi,
                                    '-Fc', '-Fao', 'smoke.as'], work)
                check(label+'/generate', p.returncode == 0 and not p.stdout and not p.stderr)
                if p.returncode:
                    continue
                p = run('strict-C99', [cc, *flags, '-fsyntax-only', 'smoke.c'], work)
                check(label+'/strict-C99', p.returncode == 0 and not p.stderr)
                code = (work/'smoke.c').read_text()
                check(label+'/nullary-is-void', bool(re.search(r'abiNull_\(void\s*\)', code)))
                check(label+'/nullary-export-is-void', bool(re.search(r'abiExportInt_\(void\s*\)', code)))
                check(label+'/address-carrier', 'abiDouble_(FiWord)' in code)
                check(label+'/character-length-order', 'abiText_(FiWord, FiWord, FiSInt, FiSInt)' in code)
                check(label+'/complex-result-policy', ('abiSC_(FiComplexSF*, FiWord)' in code) if abi == 'void'
                      else bool(re.search(r'extern FiComplexSF abiSC_\(FiWord\)', code)))
                check(label+'/callback-prototype', bool(re.search(r'abiCallback_\(FiSInt \(\*callback0\)\(FiWord\), FiWord\)', code)))
                # Preserve the independently checked artifact; the AO link
                # generates its own C without an intentional stale-output warning.
                (work/'smoke.c').rename(work/'checked.c')
                p = run('link', [root/'bin/aldor', *opts, '-Qno-musttail', '-Nsys=fortran-cmplx-'+abi,
                    '-Ccc='+cc, '-Cargs=-std=c99', '-laxllib', '-Fx=program', 'smoke.ao', 'probe.o'], work)
                check(label+'/link', p.returncode == 0 and p.stdout.strip() in (b'', b'smoke.ao:') and not p.stderr,
                      (p.stdout+p.stderr).decode('utf8', 'backslashreplace')[-1000:])
                if not p.returncode:
                    p = run('execute', [work/'program'], work)
                    check(label+'/ABI-execution', p.returncode == 0 and p.stdout == b'FORTRAN ABI PASS\n' and not p.stderr)
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, commands=commands, artifact_dir=str(out))
    text = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Fortran prototypes: '+str(counts)+' artifacts '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())

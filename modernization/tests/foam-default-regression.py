#!/usr/bin/env python3
# foam-default-regression.py: Build 42: exercise default selection,
# rollback, AO and actual generated C.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build 42: exercise default selection, rollback, AO and actual generated C."""
import argparse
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
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='build42-default-', dir=scratch))
    results, commands = {}, []
    # A world may request historical build flags. These independent invocations
    # deliberately test the compiler default and then explicit argument ordering.
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PYTHONDONTWRITEBYTECODE='1')

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0)
        if not ok:
            print('FAIL '+name, flush=True)

    def run(name, argv, work=out):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, text=True,
                               capture_output=True, timeout=240)
        except (OSError, subprocess.TimeoutExpired) as exc:
            p = subprocess.CompletedProcess(argv, 125, '', repr(exc))
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    cxx = shlex.split(os.environ.get('HOST_CXX', '/usr/bin/clang++'))
    driver = out/'options'
    p = run('compile-options', cxx+['-std=c++20', '-O2',
        '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
        str(src/'modernization/tests/foam-default-options.cpp'),
        str(root/'lib/libascomp.a'), '-lm', '-lz', '-o', str(driver)])
    check('options/build', p.returncode == 0)
    if p.returncode == 0:
        p = run('options', [driver])
        m = re.search(r'UNIT (\d+) PASS (\d+) FAIL', p.stdout)
        check('options/default-reset-level-ordering', p.returncode == 0 and
              bool(m) and m[2] == '0', int(m[1]) if m else 1)

    modern = ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']
    historical = ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new']
    fixture = src/'modernization/tests/foam-scalar-emission-float.as'
    profiles = [('default', []), ('modern', modern), ('historical', historical),
                ('last-modern', historical+modern),
                ('last-historical', modern+historical)]
    for q in (0, 3):
        artifacts = {}
        for mode, flags in profiles:
            work = out/(mode+'-Q'+str(q)); work.mkdir()
            shutil.copyfile(fixture, work/'smoke.as')
            p = run('generate', [root/'bin/aldor', '-Q'+str(q), *flags,
                                '-Ffm=source.fm', '-Fao', '-Fc', 'smoke.as'], work)
            check(work.name+'/generate', p.returncode == 0)
            if p.returncode:
                continue
            fm, c = (work/'source.fm').read_text(), (work/'smoke.c').read_text()
            artifacts[mode] = (fm, c)
            is_modern = mode in ('default', 'modern', 'last-modern')
            check(work.name+'/actual-Flo32-Mul',
                  ('(BCall Flo32_Mul' in fm) == is_modern)
            if q == 0:
                check(work.name+'/historical-SFloTimes',
                      ('(BCall SFloTimes' in fm) != is_modern)
            p = run('roundtrip', [root/'bin/aldor', '-Q0', *flags,
                                 '-Ffm=roundtrip.fm', 'smoke.ao'], work)
            check(work.name+'/AO-read', p.returncode == 0)
            p = run('interpreter', [root/'bin/aldor', '-Q0', *flags,
                                   '-Ginterp', 'smoke.ao'], work)
            check(work.name+'/execute', p.returncode == 0 and
                  not re.search(r'\(Error\)|Program fault|Unhandled Exception',
                                p.stdout+p.stderr))
        for mode, expected in [('default', 'modern'), ('last-modern', 'modern'),
                               ('last-historical', 'historical')]:
            for i, label in enumerate(('FOAM', 'C')):
                check(f'Q{q}/{mode}/{label}-identical-to-{expected}',
                      mode in artifacts and expected in artifacts and
                      artifacts[mode][i] == artifacts[expected][i])
    counts = {k: sum(v[k] for v in results.values())
              for k in ('passed', 'failed', 'skipped')}
    data = dict(suite='build42-default', counts=counts, results=results,
                commands=commands, artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(data, indent=2))
    print('Build42 default: {passed} PASS / {failed} FAIL / {skipped} SKIP'.format(**counts))
    print('Artifacts:', out)
    return int(counts['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
# conditional-atoms.py: Resolved condition identity, imported guards and
# rejection boundaries.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Resolved condition identity, imported guards and rejection boundaries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from native_test_toolchain import cxx_command
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from process_runner import run_bounded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    tests = source/'modernization/tests'
    (root/'testout').mkdir(exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='conditional-atoms-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', AXIOMXLARGS='',
               LIBPATH=str(root/'lib'), INCPATH=str(root/'include'),
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+
                    os.pathsep+os.environ['PATH'])
    inputs = [*sorted(tests.glob('conditional-atoms*')),
              source/'lib/axllib/test/if4.as']
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in inputs if p.is_file()}
    compiler_hash = hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
    results, commands = {}, []

    def run(name, argv, work):
        argv = list(map(str, argv))
        proc = run_bounded(argv, cwd=work, env=env, text=True, timeout=90)
        (work/(name+'.out')).write_text(proc.stdout)
        (work/(name+'.err')).write_text(proc.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=proc.returncode))
        return proc

    def check(name, okay, passed=1):
        results[name] = dict(passed=passed if okay else 0,
                             failed=int(not okay), skipped=0, incomplete=0)

    def clean(proc):
        return proc.returncode == 0 and not any(s in proc.stdout+proc.stderr
            for s in ('(Error)', '(Fatal Error)', 'Program fault',
                      'Assert failed', 'Unhandled Exception'))

    proc = run('unit-build', [*cxx_command(), '-std=c++20',
        '-I'+str(source/'aldor/src'), '-I'+str(root/'include'),
        tests/'conditional-atoms.cpp', root/'lib/libascomp.a',
        '-lm', '-lz', '-o', out/'unit'], out)
    check('unit/build', clean(proc))
    if clean(proc):
        proc = run('unit-execute', [out/'unit'], out)
        match = re.fullmatch(r'Conditional atoms: PASS=(\d+) FAIL=0 SKIP=0\n',
                             proc.stdout)
        check('unit/resolved-equality-normalization-logic',
              clean(proc) and bool(match), int(match[1]) if match else 1)

    negative = {
        'wrong-positive-branch':
            'bad(n: SingleInteger): SingleInteger == {\n'
            ' import from PositiveGate(n);\n'
            ' if not (n > 0) then rising() else 0; }\n',
        'wrong-negative-branch':
            'bad(n: SingleInteger): SingleInteger == {\n'
            ' import from PositiveGate(n);\n'
            ' if n > 0 then falling() else 0; }\n',
        'unrelated-binding':
            'bad(n: SingleInteger, m: SingleInteger): SingleInteger == {\n'
            ' import from PositiveGate(n);\n'
            ' if m > 0 then rising() else 0; }\n',
        'shadowed-binding':
            'bad(n: SingleInteger): SingleInteger == {\n'
            ' import from PositiveGate(n);\n'
            ' inner(n: SingleInteger): SingleInteger == {\n'
            '  if n > 0 then rising() else 0; }\n'
            ' inner(n); }\n',
        'unguarded':
            'bad(n: SingleInteger): SingleInteger == {\n'
            ' import from PositiveGate(n); rising(); }\n',
        'nested-first-only':
            'bad(n: SingleInteger, m: SingleInteger): SingleInteger == {\n'
            ' import from NestedGate(n, m);\n'
            ' if n > 0 then both() else 0; }\n',
        'nested-second-only':
            'bad(n: SingleInteger, m: SingleInteger): SingleInteger == {\n'
            ' import from NestedGate(n, m);\n'
            ' if m > 0 then both() else 0; }\n',
    }
    for q in (0, 3, 5):
        work = out/('Q'+str(q))
        work.mkdir()
        flags = [root/'bin/aldor', '-Q'+str(q), '-Wcheck', '-laxllib']
        shutil.copyfile(tests/'conditional-atoms-provider.as', work/'condprov.as')
        shutil.copyfile(tests/'conditional-atoms-client.as', work/'condtest.as')
        proc = run('provider', [*flags, '-Fao', '-Fo', 'condprov.as'], work)
        check(f'Q{q}/provider', clean(proc))
        if not clean(proc):
            continue
        (work/'condprov.as').unlink()
        proc = run('client', [*flags, '-Fao', '-Fo', '-Fx=client',
                              'condtest.as', 'condprov.o'], work)
        check(f'Q{q}/client/source-removed', clean(proc))
        if clean(proc):
            proc = run('native', [work/'client'], work)
            check(f'Q{q}/native/branch-values', clean(proc) and proc.stdout ==
                  'Conditional atoms values: PASS=10 FAIL=0 SKIP=0\n', 10)
            interp = work/'interpreter'
            interp.mkdir()
            for name in ('condprov.ao', 'condtest.ao'):
                shutil.copyfile(work/name, interp/name)
            proc = run('interpreter', [*flags, '-Ginterp', 'condtest.ao'], interp)
            check(f'Q{q}/interpreter/branch-values', clean(proc) and proc.stdout ==
                  'Conditional atoms values: PASS=10 FAIL=0 SKIP=0\n', 10)
        for name, body in negative.items():
            rejected = work/('reject-'+name)
            rejected.mkdir()
            shutil.copyfile(work/'condprov.ao', rejected/'condprov.ao')
            text = ('#include "axllib"\n#library Conditions "condprov.ao"\n'
                    'import from Conditions, SingleInteger, Boolean;\n'+body)
            (rejected/'negative.as').write_text(text)
            proc = run('compile', [*flags, '-Fao', 'negative.as'], rejected)
            check(f'Q{q}/reject/{name}', proc.returncode != 0 and
                  'no suitable meanings' in proc.stdout+proc.stderr and
                  any(s in proc.stdout+proc.stderr for s in
                      ('rising', 'falling', 'both')) and
                  'Program fault' not in proc.stdout+proc.stderr)
        historical = work/'historical'
        historical.mkdir()
        shutil.copyfile(source/'lib/axllib/test/if4.as', historical/'if4.as')
        proc = run('historical-if4', [*flags, '-Fao', '-Fo', '-Fx=if4',
                                    'if4.as'], historical)
        check(f'Q{q}/historical-if4/build', clean(proc))
        if clean(proc):
            proc = run('historical-if4-values', [historical/'if4'], historical)
            check(f'Q{q}/historical-if4/native', clean(proc) and proc.stdout == '15\n')

    check('source-inputs-preserved', all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h
                                       for p, h in hashes.items()))
    check('compiler-preserved', hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
          == compiler_hash)
    counts = {key: sum(row[key] for row in results.values())
              for key in ('passed', 'failed', 'skipped', 'incomplete')}
    data = dict(results=results, counts=counts, commands=commands,
                sourceHashes=hashes, compilerSHA256=compiler_hash,
                artifact_dir=str(out))
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Conditional atoms:', counts, '; artifacts:', out)
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__ == '__main__':
    raise SystemExit(main())

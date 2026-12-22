#!/usr/bin/env python3
# signed-shift-direction.py: Signed-direction shifts emit valid C and
# preserve values/evaluation counts.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Signed-direction shifts emit valid C and preserve values/evaluation counts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from native_test_toolchain import cc_command, cxx_command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='signed-shift-direction-', dir=scratch))
    fixture = source/'modernization/tests/signed-shift-direction.as'
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []
    compiler_hash = hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0)
        return ok

    def run(work, name, argv):
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                               text=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired) as error:
            p = subprocess.CompletedProcess(argv, 125, '', str(error))
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p

    def clean(p):
        return p.returncode == 0 and not any(text in p.stdout+p.stderr for text in
             ('Compiler bug', 'Program fault', '(Error)', '(Fatal Error)', 'Unhandled Exception'))

    for q in (0, 3, 5):
        work = out/('Q'+str(q))
        work.mkdir()
        shutil.copyfile(fixture, work/'shifts.as')
        flags = [root/'bin/aldor', '-Q'+str(q), '-Qinline-all', '-laldor']
        p = run(work, 'generate', [*flags, '-Fao', '-Fc', '-Ffm', 'shifts.as'])
        if not check(f'Q{q}/generation', clean(p)):
            continue
        code = (work/'shifts.c').read_text()
        # Ask the C compiler to diagnose even unreachable invalid shifts.
        p = run(work, 'C99', [*cc_command(), '-std=c99', '-pedantic-errors', '-O2',
                '-Werror=shift-count-negative', '-I'+str(root/'include'),
                '-c', 'shifts.c', '-o', 'shifts.o'])
        valid = check(f'Q{q}/C99-negative-count-diagnostics', clean(p))
        init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
        closure = re.search(r'FiClos (G_\w+) = &tmpClos0_\w+;', code)
        if check(f'Q{q}/initializer', bool(init and closure)) and valid:
            (work/'driver.c').write_text('#include "shifts.c"\nint main(void) { '
                +init[1]+'(); ((void (*)(FiEnv))'+closure[1]+'->prog->fun)('
                +closure[1]+'->env); return 0; }\n')
            p = run(work, 'driver-C99', [*cc_command(), '-std=c99', '-pedantic-errors',
                '-O2', '-Werror=shift-count-negative', '-I'+str(root/'include'),
                '-c', 'driver.c', '-o', 'driver.o'])
            if check(f'Q{q}/driver-C99', clean(p)):
                p = run(work, 'link', [*cxx_command(), 'driver.o',
                    root/'lib/libaldor.a', root/'lib/libaxllib.a', root/'lib/libfoam.a',
                    root/'lib/libfoamlib.a', '-lm', '-o', 'driver'])
                if check(f'Q{q}/link', clean(p)):
                    p = run(work, 'native', [work/'driver'])
                    check(f'Q{q}/native-values-and-once', clean(p) and
                          p.stdout == 'Signed shifts PASS=17 FAIL=0 SKIP=0\n', 17)
        interp = work/'interpreter'
        interp.mkdir()
        shutil.copyfile(work/'shifts.ao', interp/'shifts.ao')
        p = run(interp, 'interpreter', [*flags, '-Ginterp', 'shifts.ao'])
        check(f'Q{q}/interpreter-values-and-once', clean(p) and
              p.stdout == 'Signed shifts PASS=17 FAIL=0 SKIP=0\n', 17)
    check('compiler-preserved', hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest() == compiler_hash)
    report = dict(results=results, commands=commands, compilerSha256=compiler_hash,
                  fixtureSha256=hashlib.sha256(fixture.read_bytes()).hexdigest(), artifacts=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(row[key] for row in results.values()) for key in ('passed', 'failed', 'skipped')}
    print(f'Signed shift direction: {totals}; artifacts: {out}')
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())

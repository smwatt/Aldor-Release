#!/usr/bin/env python3
# backend-smoke.py: Generate and execute legacy FOAM
# arithmetic/record/vector backend smoke tests.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Generate and execute legacy FOAM arithmetic/record/vector backend smoke tests.

Installed but incompatible runtimes FAIL; missing optional runtimes SKIP.
No generated source or production runtime is patched. Every command, exit code
and diagnostic is retained, including C99/interpreter controls for each fixture.
"""
import argparse
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path
import re
import shlex
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path, nargs='?', default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src/'modernization/tests'
    (root/'testout').mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='backend-smoke-', dir=scratch))
    results, commands = {}, []
    env = dict(os.environ, ALDORROOT=str(root), GUILE_AUTO_COMPILE='0')

    def run(name, argv, cwd=out):
        argv = list(map(str, argv))
        try:
            proc = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, '', str(exc)
        (out/(name+'.out')).write_text(stdout)
        (out/(name+'.err')).write_text(stderr)
        commands.append(dict(name=name, argv=argv, cwd=str(cwd), returncode=rc))
        return rc == 0, stdout

    def record(name, ok=None, reason=''):
        results[name] = dict(passed=int(ok is True), failed=int(ok is False), skipped=int(ok is None), reason=reason)
        if ok is not True or os.environ.get('ALDOR_TEST_VERBOSE') == '1':
            print(f'{name}: ' + ('SKIP' if ok is None else 'PASS' if ok else 'FAIL') + (f' ({reason})' if reason else ''))

    runtimes = {'SBCL': shutil.which('sbcl'), 'Guile': shutil.which('guile')}
    for backend, binary in runtimes.items():
        required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend == 'SBCL' else 'SCHEME')) == '1'
        if binary:
            ok, version = run(backend+'-version', [binary, '--version'])
            record(backend+'/availability', ok, binary+' '+version.splitlines()[0] if version else binary)
        else:
            record(backend+'/availability', False if required else None, 'runtime not on PATH')

    for case in ('arithmetic', 'records', 'vectors', 'signed-shifts'):
        work = out/case
        work.mkdir()
        fixture = 'smoke'
        shutil.copyfile(tests/('backend-smoke-'+case+'.fm'), work/(fixture+'.fm'))
        aldor = root/'bin/aldor'
        flags = ['-Q3'] if case == 'signed-shifts' else []
        ok, _ = run(case+'-interpreter', [aldor, *flags, '-Ginterp', fixture+'.fm'], work)
        record('interpreter/'+case, ok)
        ok, _ = run(case+'-C99-generate', [aldor, *flags, '-Fc', fixture+'.fm'], work)
        if ok:
            text = (work/(fixture+'.c')).read_text()
            closure = re.search(r'extern FiClos (G_\w+_smoke);', text)
            answer = re.search(r'extern FiSInt (G_\w+_answer);', text)
            init = re.search(r'\b(INIT__0_\w+)\(void\)', text)
            ok = bool(closure and answer and init)
            if ok:
                (work/'driver.c').write_text(f'#include "{fixture}.c"\nint main(void) {{ {init[1]}(); '
                    f'((void (*)(FiEnv)){closure[1]}->prog->fun)({closure[1]}->env); '
                    f'return {answer[1]} == 42 ? 0 : 1; }}\n')
                ok, _ = run(case+'-C99-compile', shlex.split(os.environ.get('HOST_CC', 'cc')) +
                    ['-std=c99', '-pedantic-errors', '-Werror=shift-count-negative',
                     '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'], work)
            if ok:
                ok, _ = run(case+'-C99-link', shlex.split(os.environ.get('HOST_CXX', 'c++')) +
                    ['driver.o', root/'lib/libaxllib.a', root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], work)
            if ok:
                ok, _ = run(case+'-C99-run', [work/'driver'], work)
        record('C99/'+case, ok, '' if ok else 'see C99 command diagnostics')

        for backend, option, suffix, runtime in (
                ('SBCL', '-Scommon', 'lsp', 'foam_l.lsp'), ('Guile', '-Sscheme', 'scm', 'foam_s.scm')):
            output = work/(fixture+'.'+suffix)
            generated, _ = run(case+'-'+backend+'-generate', [aldor, *flags, option, '-Flsp='+str(output), fixture+'.fm'], work)
            generated = generated and output.is_file()
            record(backend+'/'+case+'/generation', generated)
            if not runtimes[backend]:
                record(backend+'/'+case+'/execution', None, 'runtime not on PATH; generated code not executed')
                continue
            runtime_path = root/'lib'/runtime
            if backend == 'SBCL':
                driver = work/'driver.lsp'
                driver.write_text(f'(load {json.dumps(sbcl_path(runtime_path))})\n(load {json.dumps(sbcl_path(output))})\n'
                    '(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (= |G-answer| 42))\n'
                    '(format t "BACKEND-SMOKE PASS~%")\n')
                argv = [runtimes[backend], '--noinform', '--script', sbcl_path(driver)]
            else:
                driver = work/'driver.scm'
                driver.write_text(f'(load {json.dumps(str(runtime_path))})\n(load {json.dumps(str(output))})\n'
                    '(|CCall| |G-smoke|)\n(if (= |G-answer| 42) '
                    '(display "BACKEND-SMOKE PASS\\n") (error "wrong result"))\n')
                argv = [runtimes[backend], '--no-auto-compile', '-s', driver]
            ok, stdout = run(case+'-'+backend+'-run', argv, work)
            record(backend+'/'+case+'/execution', generated and ok and 'BACKEND-SMOKE PASS' in stdout,
                   '' if generated and ok else 'installed backend failed; see '+case+'-'+backend+'-run.err')

    report = dict(results=results, commands=commands, artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(report, indent=2)+'\n')
    destination = os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE')
    if destination:
        Path(destination).write_text(json.dumps(report, indent=2)+'\n')
    totals = {label: sum(r[key] for r in results.values()) for label, key in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('Backend smoke: '+' '.join(f'{k}={v}' for k,v in totals.items()))
    print('Backend diagnostics: '+str(out))
    return int(bool(totals['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())

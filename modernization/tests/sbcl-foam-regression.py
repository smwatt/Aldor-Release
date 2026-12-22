#!/usr/bin/env python3
# sbcl-foam-regression.py: S2 generated Common Lisp semantic fixtures with
# C99/interpreter controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""S2 generated Common Lisp semantic fixtures with C99/interpreter controls.

Each checked-in FOAM program is independently executable as smoke.fm. Program
assertions use Halt and an observed answer; drivers add no semantic overrides.
"""
import argparse
import hashlib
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
    parser.add_argument('--case', action='append', help='fixture stem; default all S2 and original smoke fixtures')
    parser.add_argument('--q-level', type=int, choices=range(4), action='append',
                        help='optimization level; default Q0 and Q3')
    parser.add_argument('--native-profile', choices=('legacy', 'n3v2'),
                        default='n3v2' if os.environ.get('ALDOR_CALLING_CONVENTION') == 'n3v2' else 'legacy')
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    tests = src/'modernization/tests'
    fixtures = sorted(tests.glob('sbcl-s2-*.fm')) + sorted(tests.glob('backend-smoke-*.fm'))
    if args.case:
        fixtures = [f for f in fixtures if f.stem in args.case]
        if len(fixtures) != len(set(args.case)):
            parser.error('unknown or duplicate fixture selection')
    (root/'testout').mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='sbcl-foam-s2-', dir=scratch))
    results, commands, matrix = {}, [], []
    env = dict(os.environ, ALDORROOT=str(root))
    sbcl = shutil.which('sbcl')
    native_flags = ['-Qmusttail' if args.native_profile == 'n3v2' else '-Qno-musttail']

    def run(name, argv, work):
        argv = list(map(str, argv))
        try:
            proc = subprocess.run(argv, cwd=work, env=env, capture_output=True, text=True, timeout=30)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, stdout, stderr = 125, '', str(exc)
        (work/(name+'.out')).write_text(stdout)
        (work/(name+'.err')).write_text(stderr)
        commands.append(dict(name=name, argv=argv, cwd=str(work), returncode=rc))
        warnings = re.search(r'(?im)(?:warning:|\(Warning\)|caught.*WARNING)', stdout+stderr)
        return rc == 0 and not warnings, stdout

    def record(name, ok, reason=''):
        results[name] = dict(passed=int(ok is True), failed=int(ok is False), skipped=int(ok is None), reason=reason)
        if ok is not True or os.environ.get('ALDOR_TEST_VERBOSE') == '1':
            print(name+': '+('SKIP' if ok is None else 'PASS' if ok else 'FAIL'))

    for q in args.q_level or [0, 3]:
        for fixture in fixtures:
            case = f'Q{q}/'+fixture.stem
            work = out/case
            work.mkdir(parents=True)
            shutil.copyfile(fixture, work/'smoke.fm')
            aldor = root/'bin/aldor'
            written, _ = run('AO29-write', [aldor, f'-Q{q}', '-Fao=smoke.ao', '-Ffm=roundtrip.fm', 'smoke.fm'], work)
            record(case+'/AO29-write', written and (work/'smoke.ao').is_file())
            reread, _ = run('AO29-text-reencode', [aldor, '-Q0', '-Fao=roundtrip.ao', 'roundtrip.fm'], work) if written else (False, '')
            record(case+'/AO29-text-reencode', reread and (work/'roundtrip.ao').is_file())
            # Keep decoded FM evidence separate from the AO used by later
            # backend/optimizer passes. Reusing its basename made valid saved
            # snapshots look like stale products of each subsequent invocation.
            executable_input = 'smoke.fm'
            if reread:
                shutil.copyfile(work/'roundtrip.ao', work/'execution.ao')
                executable_input = 'execution.ao'
            # Successful fixture execution is profile evidence for the forms
            # present after optimization, not a claim about every branch/input.
            decoded = (work/'roundtrip.fm').read_text() if written else fixture.read_text()
            instruction_tags = sorted(set(re.findall(r'\((\w+)\b', decoded)) - {'ScalarOp', 'BitsOp'})
            carrier_tags = sorted(set(re.findall(r'\((?:GDecl|Decl)\s+(\w+)\b', decoded)))
            def witness(backend, mode, ok, executed):
                matrix.append(dict(case=fixture.stem, backend=backend, mode=mode, optimization=q,
                    status='PASS' if ok else 'FAIL', executed=executed,
                    instructions_exercised=instruction_tags, carriers_exercised=carrier_tags,
                    evidence_kind='executed fixture with independent value assertions; not branch instrumentation',
                    artifact=str(work)))
            ok, _ = run('interpreter', [aldor, f'-Q{q}', *native_flags, '-Ginterp', executable_input], work)
            record(case+'/interpreter', ok)
            witness('interpreter', 'interpreter', ok, ok)
            generated, _ = run('generate', [aldor, f'-Q{q}', '-Scommon', '-Flsp=smoke.lsp', executable_input], work)
            record(case+'/generation', generated)
            text = (work/'smoke.lsp').read_text() if (work/'smoke.lsp').is_file() else ''
            record(case+'/ANSI-declarations', generated and '(in-package "FOAM-USER")' in text
                and '(declaim' in text and '(declare-prog' not in text and '(declare-type' not in text)
            shared=os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1' or os.environ.get('ALDOR_TEST_LEVEL','full')=='stress'
            for mode in (('source','fasl') if shared else ()):
                if sbcl:
                    ok, stdout = run('SBCL-'+mode, [sbcl, '--dynamic-space-size', '4096', '--noinform', '--no-userinit', '--no-sysinit', '--script',
                        sbcl_path(tests/'sbcl-s2-driver.lsp'), sbcl_path(root/'lib/foam_l.lsp'),
                        sbcl_path(work/'smoke.lsp'), mode,
                        'overflow' if fixture.stem == 'sbcl-s2-overflow' else 'normal'], work)
                    record(case+'/SBCL-'+mode, generated and ok and 'S2 PASS' in stdout)
                    witness('SBCL', mode, generated and ok and 'S2 PASS' in stdout, generated and ok)
                else:
                    required = os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP') == '1'
                    record(case+'/SBCL-'+mode, False if required else None, 'SBCL unavailable')
            ok, _ = run('C99-generate', [aldor, f'-Q{q}', *native_flags, '-Fc=smoke.c', executable_input], work)
            if ok:
                c = (work/'smoke.c').read_text()
                clos = re.search(r'extern FiClos (G_\w+_smoke);', c)
                answer = re.search(r'extern FiSInt (G_\w+_answer);', c)
                init = re.search(r'\b(INIT__0_\w+)\(void\)', c)
                ok = bool(clos and answer and init)
            if ok:
                (work/'driver.c').write_text('#include "smoke.c"\nint main(void) { '+init[1]+'(); '
                    +'((void (*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env); '
                    +'return '+answer[1]+' == 42 ? 0 : 1; }\n')
                ok, _ = run('C99-object', shlex.split(os.environ.get('HOST_CC', 'cc'))+
                    ['-std=c99', '-pedantic-errors', '-I'+str(root/'include'), '-c', 'driver.c', '-o', 'driver.o'], work)
            if ok:
                ok, _ = run('C99-link', shlex.split(os.environ.get('HOST_CXX', 'c++'))+
                    ['driver.o', root/'lib/libaxllib.a', root/'lib/libfoam.a', root/'lib/libfoamlib.a', '-lm', '-o', 'driver'], work)
            executed = ok
            if ok:
                ok, _ = run('C99-run', [work/'driver'], work)
            record(case+'/C99', ok)
            witness('C99', args.native_profile, ok, executed)
    report = dict(results=results, commands=commands, matrix=matrix, artifact_dir=str(out),
                  deferred=[] if shared else ['shared SBCL source/FASL execution; generation/declarations and C99/interpreter controls executed here'],
                  compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    counts = {label:sum(r[field] for r in results.values()) for label,field in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('S2 assertions/executions: '+' '.join(f'{k}={v}' for k,v in counts.items()))
    print('S2 diagnostics: '+str(out))
    return int(bool(counts['FAIL']))


if __name__ == '__main__':
    raise SystemExit(main())

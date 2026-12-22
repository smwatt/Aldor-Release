#!/usr/bin/env python3
# foam-tail-regression.py: Direct Return(CCall/OCall) acceptance, with
# observed depth and C99 controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Direct Return(CCall/OCall) acceptance, with observed depth and C99 controls."""
import argparse
import json
import os
from pathlib import Path
from musttail_support import native_profiles
from native_test_toolchain import cc_command, cxx_command
import re
import resource
import subprocess
import sys
import tempfile
import time


def fixture(steps, kind, padding=False, void=False):
    """Alternating arities force replacement; closure environments remain live."""
    decl = lambda typ, name: f'(Decl {typ} "{name}" -1 4)'
    call = lambda target, args: (f'(OCall {ret} (Const {target}) (Env 0) {args})'
        if kind == 'open' or (kind == 'mixed' and target == 2) else
        f'(CCall {ret} (Clos (Env 0) (Const {target})) {args})')
    ret = 'NOp' if void else 'SInt'
    result = '(Par 1)'
    initial = call(1, f'(SInt {steps}) (SInt 0)')
    assign = f'(Set (Loc 0) {initial})'
    if void:
        assign = initial
        result = '(Values)'
    locals_ = decl('SInt', 'result') + decl('SInt', 'other')
    if padding:
        locals_ += ' '.join(decl('SInt', f'pad{i}') for i in range(2935))
    def prog(params, locals_, body, fmt=0):
        return f'(Prog 0 2 {ret} {fmt} 0 0 0 0 (DDecl Params {params}) (DDecl Locals {locals_}) (DFluid) (DEnv 4) (Seq {body}))'
    params = decl('SInt', 'n') + decl('SInt', 'acc')
    effect = '(Set (Glo 1) (SInt 42))' if void else ''
    a_call = call(2, "(BCall SIntPrev (Par 0)) (BCall SIntNext (Par 1)) (SInt 123)")
    b_call = call(1, "(Par 0) (Par 1)")
    a = prog(params, '', f'(If (BCall SIntEQ (Par 0) (SInt 0)) 0) (Return {a_call}) (Label 0) {effect} (Return {result})')
    b = prog(params + decl('SInt', 'ignored'), '', f'(Return {b_call})')
    return f'''(Unit (DFmt
(DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam))
(DDecl Consts {decl('Prog', 'smoke')} {decl('Prog', 'a')} {decl('Prog', 'b')})
(DDecl LocalEnv) (DDecl Fluids) (DDecl Locals)
(DDecl Multis))
(DDef (Def (Const 0) (Prog 0 2 NOp 0 8192 0 0 0 (DDecl Params)
(DDecl Locals {locals_}) (DFluid) (DEnv 4)
(Seq {assign} (If (BCall SIntEQ {"(Glo 1)" if void else "(Loc 0)"} (SInt {42 if void else steps})) 0)
(BCall Halt (SInt 104)) (Label 0) (Set (Glo 1) (SInt 42)) (Return (Values)))))
(Def (Const 1) {a}) (Def (Const 2) {b})
(Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0))))'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    args = ap.parse_args()
    root, src = args.build_root.resolve(), args.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='foam-tail-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    aldor = root/'bin/aldor'
    results, commands, measurements = {}, [], {}
    profiles,capability=native_profiles(out)
    native_musttail=capability['status']=='PASS'
    def run(work, name, argv, stats=False, musttail=True, **kwargs):
        # Exercise Strategy C's interpreter transfer loop explicitly while
        # disabling the optimizer's self-tail rewrite. Option-off recursion
        # intentionally retains ordinary interpreter calls and can grow the
        # native stack; it is not the opt-in tail-call acceptance path.
        if argv[0] == aldor:
            mode = '-Qmusttail' if musttail else '-Qno-musttail'
            argv=[aldor,mode,'-Qno-self-tail',*argv[1:]]
        start = time.monotonic()
        try:
            p = subprocess.run(list(map(str, argv)), cwd=work, env=dict(env, **({'ALDOR_FINT_TAIL_STATS':'1'} if stats else {})), capture_output=True, text=True, timeout=120, **kwargs)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, stdout, stderr = 125, '', str(e)
        elapsed = time.monotonic()-start
        (work/(name+'.out')).write_text(stdout)
        (work/(name+'.err')).write_text(stderr)
        commands.append(dict(argv=list(map(str, argv)), cwd=str(work), rc=rc, seconds=elapsed,
            environment_overrides={'ALDOR_FINT_TAIL_STATS':'1'} if stats else {}))
        clean = not re.search(r'\b(?:Error|Warning|Fatal|fault|Halt|halt|unhandled|assertion)\b', stdout+'\n'+stderr)
        return rc == 0 and clean, stdout, stderr, elapsed
    def record(name, ok):
        results[name] = bool(ok)
        print(name+': '+('PASS' if ok else 'FAIL'), flush=True)
    def stats(stderr):
        m = re.fullmatch(r'FINT tail transfers=(\d+) max-frames=(\d+) native-span=(\d+)\n', stderr)
        return tuple(map(int, m.groups())) if m else None
    for kind, pad, void in [('open',False,False), ('closed',False,False), ('mixed',True,False), ('mixed',False,True)]:
        case = kind+('-boundary' if pad else '')+('-void' if void else '')
        work = out/case
        work.mkdir()
        observed = []
        for n in (100, 10000, 1000000):
            (work/'smoke.fm').write_text(fixture(n, kind, pad, void))
            ok, stdout, stderr, elapsed = run(work, 'interp-'+str(n), [aldor, '-Ginterp', 'smoke.fm'], True)
            measure = stats(stderr)
            record(case+'/interp-'+str(n), ok and stdout == '' and measure is not None and measure[0] >= 2*n)
            observed.append(measure)
            measurements[case+'/'+str(n)] = dict(stats=measure, seconds=elapsed)
        record(case+'/bounded-depth', all(observed) and
               observed[0][1:] == observed[1][1:] == observed[2][1:])
        # Keep generated .ao products isolated from the interpreter runs. Aldor
        # otherwise warns that the sidecar is stale when the FM input changes,
        # and that warning was incorrectly treated as a C-generation failure.
        cwork = work/'c99'
        cwork.mkdir()
        (cwork/'smoke.fm').write_text(fixture(100, kind, pad, void))
        ok, _, stderr, _ = run(cwork, 'generate-c', [aldor, '-Fc', 'smoke.fm'],musttail=native_musttail)
        c = (cwork/'smoke.c').read_text() if (cwork/'smoke.c').exists() else ''
        clos = re.search(r'extern FiClos (G_\w+_smoke);', c)
        answer = re.search(r'extern FiSInt (G_\w+_answer);', c)
        init = re.search(r'\b(INIT__0_\w+)\(void\)', c)
        ok = ok and not stderr and bool(clos and answer and init)
        if ok:
            (cwork/'driver.c').write_text('#include "smoke.c"\n#include <stdio.h>\nint main(void) { '+init[1]+'(); ((void (*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env); if ('+answer[1]+' != 42) return 1; puts("PASS"); return 0; }\n')
            ok, _, _, _ = run(cwork, 'compile', cc_command()+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'])
        if ok:
            ok, _, _, _ = run(cwork, 'link', cxx_command()+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'])
        if ok:
            ok, stdout, stderr, _ = run(cwork, 'native', [cwork/'driver'])
            ok = ok and stdout == 'PASS\n' and not stderr
        record(case+'/C99', ok)
    for stem, expected in [('foam-tail-call','1000000\n50\n17\n'),('foam-tail-fluid-exn','1\n77\nfinally\n88\n'),('foam-tail-boundaries','42\n1\n2\n3\n42\n3\ninner-finally\nouter-finally\n17\n11,22\n'),('foam-tail-multi','2000003\n')]:
        work = out/stem
        work.mkdir()
        text = (src/'modernization/tests'/(stem+'.as')).read_text()
        # Retain the original development examples, while keeping distro standalone.
        example = src.parent/'dev/tests'/(stem+'.as')
        mirrored = not example.exists() or example.read_text() == text
        interp = work/'interpreter'
        interp.mkdir()
        (interp/'test.as').write_text(text)
        # The protected throwStep chain deliberately owns fluid and native
        # exception cleanup at every recursive level. Keep -Qmusttail enabled
        # so this also checks that those obligations remain valid in opt-in
        # mode; the frame measurement proves they were not eliminated.
        musttail_interp = not stem.endswith('boundaries')
        ok, stdout, stderr, elapsed = run(interp, 'interp', [aldor,'-ginterp','test.as'],True,
                                          musttail=musttail_interp)
        measure = stats(stderr)
        if stem.endswith('boundaries'):
            accepted_stats = measure is not None and measure[0] == 0 and measure[1] >= 1000
        else:
            accepted_stats = measure is not None and measure[0] >= (1000000 if stem.endswith('call') else 1)
        if stem.endswith('multi'):
            accepted_stats = measure is not None and measure[0] >= 2000000
        record(stem+'/interpreter', ok and stdout == expected and accepted_stats)
        if stem.endswith('boundaries'):
            # Each activation owns cleanup, so frame growth is required.
            # Promotion must not add an interpreter/native/interpreter detour.
            optin = work/'interpreter-optin'
            optin.mkdir()
            (optin/'test.as').write_text(text)
            opt_ok, opt_out, opt_err, opt_seconds = run(
                optin, 'interp', [aldor,'-ginterp','test.as'],True,musttail=True)
            opt_measure = stats(opt_err)
            record(stem+'/interpreter-option-on', opt_ok and opt_out == expected and
                   opt_measure is not None and opt_measure[1] >= 1000)
            measurements[stem+'/n3v2'] = dict(stats=opt_measure,seconds=opt_seconds)
        if stem.endswith('exn'):
            record(stem+'/ordinary-fluid-frames', measure is not None and measure[1] >= 100 and measure[0] < 200)
        measurements[stem] = dict(stats=measure, seconds=elapsed)
        foam = work/'foam'
        foam.mkdir()
        (foam/'test.as').write_text(text)
        ok, _, stderr, _ = run(foam, 'foam', [aldor,'-Ffm','test.as'])
        fm = (foam/'test.fm').read_text() if (foam/'test.fm').exists() else ''
        names = ('tailCount',) if stem.endswith('call') else ('boundStep','throwBoundStep') if stem.endswith('exn') else ('a','b') if stem.endswith('multi') else ('throwStep',)
        if stem.endswith('multi'):
            eligible_foam = ('(MFmt' in fm and '(CCall\n' in fm and
                             'test_nextA_' in fm and 'test_nextB_' in fm)
            cgen = work/'cgen'
            cgen.mkdir()
            (cgen/'test.as').write_text(text)
            c_ok, _, c_err, _ = run(cgen, 'generate-c', [aldor,'-Fc','test.as'])
            generated = (cgen/'test.c').read_text() if (cgen/'test.c').exists() else ''
            record(stem+'/mandatory-C-tail', c_ok and not c_err and
                   generated.count('__attribute__((musttail)) return') >= 2)
        else:
            eligible_foam = all(re.search(r'\(Return\s+\(OCall\s+Word\s+\(Const \d+ '+name+r'\)',fm) for name in names)
        record(stem+'/eligible-FOAM', ok and not stderr and mirrored and eligible_foam)
        small = text if stem.endswith('multi') and native_musttail else text.replace('1000000','100').replace('2000000','100')
        native = work/'native'
        native.mkdir()
        (native/'small.as').write_text(small)
        ok, _, stderr, _ = run(native,'native-build',[aldor,'-Fx=small','-laxllib','small.as'],musttail=native_musttail)
        if ok and not stderr:
            kwargs = {}
            if stem.endswith('multi'):
                def small_stack():
                    resource.setrlimit(resource.RLIMIT_STACK, (256 * 1024, 256 * 1024))
                kwargs['preexec_fn'] = small_stack
            ok, stdout, stderr, _ = run(native,'native',[native/'small'],**kwargs)
            small_expected = ('2000003\n' if native_musttail else '103\n') if stem.endswith('multi') else expected.replace('1000000','100').replace('2000000','100')
            ok = ok and stdout == small_expected and not stderr
        else:
            ok = False
        record(stem+'/native-differential',ok)
    child_file = out/'fluid-results.json'
    child_env = dict(env, ALDOR_FLUID_RESULT_FILE=str(child_file))
    child = subprocess.run([sys.executable, str(src/'modernization/tests/foam-fluid-regression.py'),
                            str(root), str(src)], env=child_env, capture_output=True, text=True, timeout=120)
    (out/'fluid-runner.out').write_text(child.stdout)
    (out/'fluid-runner.err').write_text(child.stderr)
    if child_file.exists():
        fluid_results = json.loads(child_file.read_text())
        for name, passed in fluid_results['results'].items():
            record('fluids/'+name, passed)
        record('fluids/runner-status', child.returncode == 0 and not child.stderr)
    else:
        record('fluids/runner-status', False)
    instruction_file = out/'instruction-results.json'
    routine=os.environ.get('ALDOR_TEST_LEVEL','full')=='routine'
    instruction = subprocess.CompletedProcess([],0,'','') if routine else subprocess.run([sys.executable, str(src/'modernization/tests/foam-fluid-instructions.py'),
                                   str(root), str(src)], env=dict(env, ALDOR_INSTRUCTION_RESULT_FILE=str(instruction_file)),
                                   capture_output=True, text=True, timeout=900)
    (out/'instruction-runner.out').write_text(instruction.stdout)
    (out/'instruction-runner.err').write_text(instruction.stderr)
    instruction_skips = 0
    instruction_gate = {'status': 'DEFERRED' if routine else 'FAIL', 'reason': 'specialized instruction comparison belongs to full/stress' if routine else 'instruction result file unavailable'}
    if instruction_file.exists():
        instruction_data = json.loads(instruction_file.read_text())
        instruction_skips = instruction_data['skipped']
        instruction_gate = dict(results=instruction_data['results'],
                                skipped=instruction_skips,
                                artifact_dir=instruction_data.get('artifact_dir'))
        if instruction_skips:
            instruction_gate['status'] = 'SKIP'
            instruction_gate['reason'] = instruction_data.get('reason', 'unsupported host/toolchain')
        elif instruction.returncode or instruction.stderr or not all(instruction_data['results'].values()):
            instruction_gate['status'] = 'FAIL'
            instruction_gate['reason'] = instruction_data.get('reason', 'instruction assertion/command failed; see retained diagnostics')
        else:
            instruction_gate['status'] = 'PASS'
    print('Instruction trace subgate: '+instruction_gate['status']+
          (' ('+instruction_gate['reason']+')' if instruction_gate.get('reason') else ''),
          flush=True)
    report = dict(results=results, commands=commands, measurements=measurements,
        instruction_gate=instruction_gate,
        environment={key:env[key] for key in ('ALDORROOT','PATH')}, artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'FOAM tail: PASS={sum(results.values())} FAIL={sum(not x for x in results.values())} SKIP={instruction_skips}')
    print('Artifacts: '+str(out))
    return int(not all(results.values()) or not (instruction_gate['status'] in ('PASS','SKIP') or (routine and instruction_gate['status']=='DEFERRED')))


if __name__ == '__main__':
    raise SystemExit(main())

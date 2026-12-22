#!/usr/bin/env python3
# legacy-array-floats.py: Legacy atof conversions: shared bit results,
# carriers and one-result calls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Legacy atof conversions: shared bit results, carriers and one-result calls.

The midpoint witness intentionally rounds through double before float, as the
native ABI does. This is not a correctly-rounded direct decimal-to-float claim.
All operands share one generated program per profile; no per-value host startup.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from native_test_toolchain import sbcl_path, cc_command, cxx_command


# Expected numerical values are independent of the production parser. In the
# midpoint case the final decimal digits disappear at binary64 precision;
# binary32 then rounds its exact halfway value to the even significand 1.
CASES = (
    ('2.3', 2.3), ('1.0000000000000002', 1.0000000000000002),
    ('1.0000000596046447753906250000000001', 1.000000059604644775390625),
    ('-0.0', -0.0), ('0.0', 0.0), ('123', 123.0), ('1.25e2', 125.0),
    ('1e-100', 1e-100), ('junk', 0.0), ('(', 0.0),
    ('12.5tail', 12.5), ('0x1.8p2', 6.0), ('7\0ignored', 7.0),
)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='legacy-array-floats-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', LC_ALL='C')
    results, commands = {}, []

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0, incomplete=0)

    def run(name, argv, work):
        p = subprocess.run(list(map(str, argv)), cwd=work, env=env,
                           capture_output=True, text=True, timeout=120)
        (work/(name+'.out')).write_text(p.stdout)
        (work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(work), exit=p.returncode))
        return p

    checks, cl_checks, scm_checks = [], [], []
    for text, value in CASES:
        codes = [ord(c) for c in text] + [0]
        arr = '(Arr Char '+' '.join(map(str, codes))+')'
        for width, op in ((32, 'SFlo'), (64, 'DFlo')):
            bits = int.from_bytes(struct.pack('>f' if width == 32 else '>d', value), 'big')
            actual = f'(BCall Flo{width}_BitcastBits{width} (BCall ArrTo{op} {arr}))'
            literal = f'(Bits{width} '+ ' '.join(str((bits >> (8*i)) & 255) for i in range(width//8))+')'
            checks.append(f'(BCall Bits{width}_EQ {actual} {literal})')
            chars = ' '.join(f'(code-char {n})' for n in codes)
            cl_checks.append(f'''(let* ((calls 0) (r (multiple-value-list
              (|ArrTo{op}| (progn (incf calls) (coerce (list {chars}) 'string))))))
              (assert (and (= calls 1) (= (length r) 1)
                (typep (car r) '{'single-float' if width == 32 else 'double-float'})
                (= (|FoamFloat{width}Bits| (car r)) {bits}))))''')
            chars = ' '.join(f'(integer->char {n})' for n in codes)
            scm_checks.append(f'''(let* ((calls 0) (r (call-with-values
              (lambda () (|ArrTo{op}| (begin (set! calls (+ calls 1)) (string {chars})))) list)))
              (unless (and (= calls 1) (= (length r) 1) (inexact? (car r))
                (= (|FoamFloat{width}Bits| (car r)) {bits})) (error "ArrTo{op} contract" r)))''')
    seq = []
    for i, predicate in enumerate(checks):
        seq.extend((f'(If (Cast Bool {predicate}) {i})', '(BCall Halt (SInt 104))', f'(Label {i})'))
    fixture = '''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "answer" -1 4 0 Foam))
      (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
      (DDef (Def (Const 0) (Prog 0 LABELS NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals)
        (DFluid) (DEnv 4) (Seq '''+' '.join(seq)+f''' (Set (Glo 1) (SInt {len(checks)}))
        (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0))))'''
    fixture = fixture.replace('LABELS', str(len(checks)))
    for profile, opts in (('modern', ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']),
                          ('historical', ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])):
        for q in (0, 3):
            label = f'{profile}/Q{q}'
            work = out/profile/str(q)
            work.mkdir(parents=True)
            (work/'smoke.fm').write_text(fixture)
            p = run('interpreter', [root/'bin/aldor', *opts, f'-Q{q}', '-Ginterp', 'smoke.fm'], work)
            check(label+'/interpreter', p.returncode == 0 and not p.stdout+p.stderr, len(checks))
            p = run('C-generate', [root/'bin/aldor', *opts, f'-Q{q}', '-Fc', 'smoke.fm'], work)
            check(label+'/C-generation', p.returncode == 0 and not p.stdout+p.stderr)
            if p.returncode == 0:
                code = (work/'smoke.c').read_text()
                clos = re.search(r'extern FiClos (G_\w+_smoke);', code)
                init = re.search(r'\b(INIT__0_\w+)\(void\)', code)
                if not clos or not init:
                    check(label+'/C-entry', False)
                else:
                    (work/'driver.c').write_text('#include "smoke.c"\nint main(void){fiInitialiseFpu();'+
                        init[1]+'();fiCall0(void,'+clos[1]+');return 0;}\n')
                    p = run('C99', [*cc_command(), '-std=c99', '-pedantic-errors', '-I'+str(root/'include'),
                                    '-c', 'driver.c', '-o', 'driver.o'], work)
                    check(label+'/C99', p.returncode == 0 and not p.stderr)
                    if p.returncode == 0:
                        p = run('link', [*cxx_command(), 'driver.o', root/'lib/libaxllib.a',
                            root/'lib/libfoamlib.a', root/'lib/libfoam.a', '-lm', '-o', 'program'], work)
                        check(label+'/link', p.returncode == 0 and not p.stderr)
                        if p.returncode == 0:
                            p = run('native', [work/'program'], work)
                            check(label+'/native', p.returncode == 0 and not p.stdout+p.stderr, len(checks))
            if (work/'smoke.c').exists():
                (work/'smoke.c').rename(work/'native-generated.c')
            for host, target, ext, runtime in (('SBCL','common','lsp','foam_l.lsp'), ('Guile','scheme','scm','foam_s.scm')):
                if not shutil.which('sbcl' if host == 'SBCL' else 'guile'):
                    check(label+'/'+host+'/required-runtime', False)
                    continue
                p = run(host+'-generate', [root/'bin/aldor', *opts, f'-Q{q}', '-S'+target, '-Flsp=smoke.'+ext, 'smoke.fm'], work)
                check(label+'/'+host+'/generation', p.returncode == 0 and not p.stdout+p.stderr)
                if p.returncode: continue
                for mode in ('source', 'compiled'):
                    if host == 'SBCL':
                        driver = '(load '+json.dumps(sbcl_path(root/'lib'/runtime))+')\n'
                        driver += '(load '+('(compile-file "smoke.lsp" :verbose nil :print nil)' if mode == 'compiled' else '"smoke.lsp"')+')\n'
                        driver += '(in-package "FOAM")\n'+'\n'.join(cl_checks)
                        driver += f'\n(in-package "FOAM-USER") (|CCall| |G-smoke|) (assert (= |G-answer| {len(checks)}))\n'
                        argv = ['sbcl','--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script',mode+'.lsp']
                    else:
                        driver = '(load '+json.dumps(str(root/'lib'/runtime))+')\n'
                        driver += ('(use-modules (system base compile)) (compile-file "smoke.scm" #:output-file "smoke.go" #:env (current-module)) (load-compiled "smoke.go")\n' if mode == 'compiled' else '(load "smoke.scm")\n')
                        driver += '\n'.join(scm_checks)+f'\n(|CCall| |G-smoke|) (unless (= |G-answer| {len(checks)}) (error "FOAM checks"))\n'
                        argv = ['guile','--no-auto-compile','-s',mode+'.scm']
                    driver += '(display "ARRAY FLOAT PASS\\n")\n' if host == 'Guile' else '(format t "ARRAY FLOAT PASS~%")\n'
                    (work/(mode+'.'+ext)).write_text(driver)
                    p = run(host+'-'+mode, argv, work)
                    check(label+'/'+host+'/'+mode, p.returncode == 0 and p.stdout == 'ARRAY FLOAT PASS\n' and not p.stderr, 2*len(checks))
    counts = {k: sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data = dict(results=results, counts=counts, commands=commands, artifact_dir=str(out))
    encoded = json.dumps(data, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'): Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Legacy array floats: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed']))


if __name__ == '__main__': raise SystemExit(main())

#!/usr/bin/env python3
# foam-b41-0-regression.py: B41.0: Bool/Word distinction and exact small-
# Bits transport, on four backends.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.0: Bool/Word distinction and exact small-Bits transport, on four backends."""
import argparse
import collections
import json
import os
from pathlib import Path
from native_test_toolchain import sbcl_path, native_c_compilers, source_calling_flag
import re
import shlex
import shutil
import subprocess
import tempfile


def bits(w, n):
    return f'(Bits{w} ' + ' '.join(map(str, (n & ((1 << w)-1)).to_bytes(max(1, w//8), 'little'))) + ')'


def equal(w, expr, n):
    return f'(Cast Bool (BCall Bits{w}_EQ {expr} {bits(w, n)}))'


def echo(tag):
    return f'''(Prog 0 0 {tag} 4 256 0 0 0 (DDecl Params (Decl {tag} "arg" -1 4))
      (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Par 0))))'''


def unit(statements, checks, locals='', functions=(), formats=(), globals='', definitions=''):
    # Keep each hosted CFG small, without reducing the asserted workload.
    # IB_DONTINLINEME prevents Q3 from recombining the checking procedures.
    if len(checks)>64 and not statements and not locals and not functions:
        functions=[]; calls=[]
        for start in range(0,len(checks),48):
            group=checks[start:start+48]
            body=' '.join(f'(If {c} {i}) (BCall Halt (SInt 97)) (Label {i})' for i,c in enumerate(group))
            functions.append(f'''(Prog 0 {len(group)} NOp 0 256 0 0 0 (DDecl Params)
              (DDecl Locals) (DFluid) (DEnv 4) (Seq {body} (Return (Values))))''')
            calls.append(f'(OCall NOp (Const {len(functions)}) (Env 0))')
        return unit(calls, [], functions=functions, formats=formats, globals=globals, definitions=definitions)
    body = list(statements)
    for i, check in enumerate(checks):
        body += [f'(If {check} {i})', '(BCall Halt (SInt 97))', f'(Label {i})']
    body += ['(Set (Glo 1) (SInt 42))', '(Return (Values))']
    return f'''(Unit (DFmt
     (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "observed" -1 4 0 Foam) {globals})
     (DDecl Consts (Decl Prog "smoke" -1 4) {' '.join(f'(Decl Prog "echo{i}" -1 4)' for i in range(1,len(functions)+1))})
     (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {' '.join(formats)})
     (DDef (Def (Const 0) (Prog 0 {len(checks)} NOp 0 8192 0 0 0 (DDecl Params)
     (DDecl Locals {locals}) (DFluid) (DEnv 4) (Seq {' '.join(body)})))
     {' '.join(f'(Def (Const {i}) {f})' for i,f in enumerate(functions,1))}
     (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0)) {definitions}))'''


def fixtures():
    checks = []
    for op, value, expected in [('CharIsDigit',55,1),('CharIsDigit',65,0),
                                ('CharIsLetter',65,1),('CharIsLetter',55,0)]:
        checks.append(f'(BCall SIntEQ (Cast SInt (BCall {op} (Char {value}))) (SInt {expected}))')
    for n in (0, 1):
        checks += [f'(BCall BoolEQ (Bool {n}) (BCall Bool{"True" if n else "False"}))',
                   f'(BCall BoolEQ (BCall BoolNot (Bool {n})) (Bool {1-n}))',
                   equal(1, f'(Cast Bits1 (Bool {n}))', n),
                   f'(BCall BoolEQ (Cast Bool {bits(1,n)}) (Bool {n}))',
                   f'(BCall SIntEQ (Cast SInt (OCall Word (Const 1) (Env 0) (Cast Word (Bool {n})))) (SInt {n}))',
                   f'(BCall BoolEQ (Cast Bool (OCall Word (Const 1) (Env 0) (Cast Word (SInt {n})))) (Bool {n}))']
        for b in (0, 1):
            for op, value in [('And', n & b), ('Or', n | b), ('EQ', int(n == b)), ('NE', int(n != b))]:
                checks.append(f'(BCall BoolEQ (BCall Bool{op} (Bool {n}) (Bool {b})) (Bool {value}))')
    yield 'bool-word', unit([], checks, functions=[echo('Word')]), len(checks)

    checks = []
    for w in (1, 2, 4):
        mask = (1 << w)-1
        values = sorted({0, 1, mask >> 1, 1 << (w-1), mask})
        checks += [equal(w, f'(BCall Bits{w}_Zero)', 0), equal(w, f'(BCall Bits{w}_Ones)', mask),
                   equal(w, f'(Cast Bits{w} (Bits8 255))', mask)]
        for a in values:
            checks += [equal(w, f'(BCall Bits{w}_Not {bits(w,a)})', ~a),
                       equal(w, f'(BCall Bits{w}_Reverse1 {bits(w,a)})', int(f'{a:0{w}b}'[::-1],2)),
                       equal(8, f'(BCall Convert8_ZeroExtend{w} {bits(w,a)})', a),
                       equal(8, f'(BCall Convert8_SignExtend{w} {bits(w,a)})', a-(1 << w) if a & (1 << (w-1)) else a),
                       equal(w, f'(BCall Bits8_Trunc{w} (Bits8 {a+16}))', a+16)]
            for b in values:
                expected = dict(And=a&b, Or=a|b, Xor=a^b, AndNot=a&~b, OrNot=a|~b,
                                Nand=~(a&b), Nor=~(a|b), Xnor=~(a^b), EQ=int(a==b), NE=int(a!=b))
                for op, value in expected.items():
                    checks.append(equal(1 if op in ('EQ','NE') else w,
                                        f'(BCall Bits{w}_{op} {bits(w,a)} {bits(w,b)})', value))
                positions = [i for i in range(w) if b & (1 << i)]
                compressed = sum(((a >> i) & 1) << j for j,i in enumerate(positions))
                expanded = sum(((a >> j) & 1) << i for j,i in enumerate(positions))
                checks += [equal(w, f'(BCall Bits{w}_Compress {bits(w,a)} {bits(w,b)})', compressed),
                           equal(w, f'(BCall Bits{w}_Expand {bits(w,a)} {bits(w,b)})', expanded)]
            for count in (0, 1, w, w+1):
                c = count % w
                expected = dict(ShL=(a << count) if count < w else 0,
                                ShR=(a >> count) if count < w else 0,
                                RotL=(a << c) | (a >> (w-c)), RotR=(a >> c) | (a << (w-c)))
                for op, value in expected.items():
                    checks.append(equal(w, f'(BCall Bits{w}_{op} {bits(w,a)} {bits(64,count)})', value))
        if w > 1:
            checks.append(equal(w, f'(BCall Bits{w}_Concat {bits(w//2,1)} {bits(w//2,0)})', 1 << (w//2)))
    yield 'small-bits', unit([], checks), len(checks)

    tags = ('Bool', 'Bits1', 'Bits2', 'Bits4')
    declarations = []
    statements = []
    checks = []
    funcs = [echo(t) for t in tags]
    fields = ' '.join(f'(Decl {t} "f{i}" -1 4)' for i,t in enumerate(tags))
    for i,t in enumerate(tags):
        declarations += [f'(Decl {t} "v{i}" -1 4)']
        value = '(Bool 1)' if i == 0 else bits(1 << (i-1), (1 << (1 << (i-1)))-1)
        statements += [f'(Set (Loc {i}) (OCall {t} (Const {i+1}) (Env 0) {value}))']
    declarations += ['(Decl Rec "r" -1 5)', '(Decl Arr "a" -1 2)', '(Decl Clos "closure" -1 4)',
                     '(Decl Bool "m0" -1 4)', '(Decl Bits1 "m1" -1 4)',
                     '(Decl Bits2 "m2" -1 4)', '(Decl Bits4 "m3" -1 4)']
    statements += ['(Set (Loc 4) (RNew 5))', '(Set (Loc 5) (ANew Bool (SInt 2)))',
                   '(Set (AElt Bool (SInt 0) (Loc 5)) (Bool 0))',
                   '(Set (AElt Bool (SInt 1) (Loc 5)) (Loc 0))']
    for i,t in enumerate(tags):
        statements += [f'(Set (RElt 5 (Loc 4) {i}) (Loc {i}))',
                       f'(Set (Loc 6) (Clos (Env 0) (Const {i+1})))',
                       f'(Set (Glo {i+2}) (CCall {t} (Loc 6) (RElt 5 (Loc 4) {i})))']
        condition = lambda e, i=i: f'(BCall BoolEQ {e} (Bool 1))' if i == 0 else equal(1 << (i-1),e,(1 << (1 << (i-1)))-1)
        checks += [condition(f'(Loc {i})'), condition(f'(RElt 5 (Loc 4) {i})'), condition(f'(Glo {i+2})'),
                   condition(f'(Loc {i+7})') if i else '(BCall BoolNot (Loc 7))']
    multi = f'''(Prog 0 0 NOp 6 256 0 0 0 (DDecl Params {fields}) (DDecl Locals)
      (DFluid) (DEnv 4) (Seq (Return (Values (BCall BoolNot (Par 0)) (Par 1) (Par 2) (Par 3)))))'''
    funcs += [multi]
    statements += ['(Set (Values (Loc 7) (Loc 8) (Loc 9) (Loc 10)) (MFmt 6 (OCall NOp (Const 5) (Env 0) (Loc 0) (Loc 1) (Loc 2) (Loc 3))))']
    checks += ['(BCall BoolEQ (AElt Bool (SInt 0) (Loc 5)) (Bool 0))', '(BCall BoolEQ (AElt Bool (SInt 1) (Loc 5)) (Bool 1))']
    for i,w in enumerate((1,2,4)):
        declarations += [f'(Decl Arr "bitsArray{w}" -1 {84+i})']
        statements += [f'(Set (Loc {11+i}) (ANew Bits{w} (SInt 2)))',
                       f'(Set (AElt Bits{w} (SInt 0) (Loc {11+i})) {bits(w,1)})',
                       f'(Set (AElt Bits{w} (SInt 1) (Loc {11+i})) {bits(w,(1<<w)-1)})']
        checks += [equal(w, f'(AElt Bits{w} (SInt 0) (Loc {11+i}))',1),
                   equal(w, f'(AElt Bits{w} (SInt 1) (Loc {11+i}))',(1<<w)-1)]
    globals = ' '.join(f'(GDecl {t} "out{i}" -1 4 0 Foam)' for i,t in enumerate(tags))
    definitions = ' '.join(f'(Def (Glo {i+2}) '+('(Bool 0)' if i==0 else bits(1 << (i-1),0))+')'
                           for i in range(len(tags)))
    yield 'transport', unit(statements, checks, ' '.join(declarations), funcs,
                           [f'(DDecl Records {fields})', f'(DDecl Multis {fields})'], globals, definitions), len(checks)
    yield 'negative-execution', unit([], ['(Bool 0)']), 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('build_root',type=Path); p.add_argument('source_root',type=Path)
    p.add_argument('--cfold-new',action='store_true',help='B41.2 opt-in; enable only cfold/ffold beyond the selected Q level')
    p.add_argument('--case',choices=['bool-word','small-bits','transport','negative-execution','separate-source','folder-numeric','control-flow','peep-semantic','scalar-transition','scalar-lowering','record-structural','pointer-identity','dead-expressions'])
    p.add_argument('--historical-profile',action='store_true',help='Pin the historical differential reference before individual opt-ins')
    p.add_argument('--scalar-emit',action='store_true',help='B41.5 opt-in scalar generation and final lowering')
    p.add_argument('--backend',choices=('both','native'),default='both',help='native keeps both C compiler controls and the interpreter')
    p.add_argument('--peep-new',action='store_true',help='B41.4 opt-in replacement; retain the selected optimization level')
    a = p.parse_args(); root=a.build_root.resolve(); src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.0-',dir=scratch))
    results={}; commands=[]; env=dict(os.environ,ALDORROOT=str(root),GUILE_AUTO_COMPILE='0',
                                    PATH=str(root/'toolbin')+os.pathsep+str(root/'bin')+os.pathsep+os.environ.get('PATH',''))
    def check(name, ok, count=1, reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(ok is False),skipped=int(ok is None),reason=reason)
        if ok is not True: print(('SKIP ' if ok is None else 'FAIL ')+name,flush=True)
    def run(name, argv, work=out):
        argv=list(map(str,argv))
        if a.historical_profile and argv[0]==str(root/'bin/aldor'):
            argv[1:1]=['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new']
        if a.scalar_emit and argv[0]==str(root/'bin/aldor'):argv[-1:-1]=['-Qscalar-emit']
        if a.peep_new and argv[0]==str(root/'bin/aldor'):
            argv[-1:-1]=['-Qpeep-new']
        if a.cfold_new and argv[0]==str(root/'bin/aldor'):
            argv[-1:-1]=['-Qcfold-new','-Qcfold','-Qffold']
        try:
            r=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=180)
            rc,so,se=r.returncode,r.stdout,r.stderr
        except (OSError,subprocess.TimeoutExpired) as e: rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(name=name,argv=argv,cwd=str(work),returncode=rc))
        return rc,so,se
    # The two explicit C compiler controls must not relabel HOST_CC as Clang.
    compilers = list(native_c_compilers(optional_gcc=True))
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'))
    rc,so,se=run('metadata-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-b41-0.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'metadata'])
    check('metadata-build',rc==0)
    if rc==0:
        rc,so,se=run('metadata',[out/'metadata']);check('metadata',rc==0 and so.strip().isdigit(),int(so) if so.strip().isdigit() else 1)
    # Separately compiled Aldor clients use the root's actual calling convention.
    source_profile = source_calling_flag()
    selected_fixtures=fixtures()
    if a.case in ('folder-numeric','control-flow','peep-semantic','scalar-transition','scalar-lowering','record-structural','pointer-identity','dead-expressions'):
        import importlib.util
        import sys
        fixture_file={'folder-numeric':'foam-b41-2-cases.py','control-flow':'foam-b41-3-cases.py','peep-semantic':'foam-b41-4-cases.py','scalar-transition':'foam-b41-5-cases.py','scalar-lowering':'foam-b41-5b-cases.py','record-structural':'foam-record-structural-cases.py','pointer-identity':'foam-pointer-identity-cases.py','dead-expressions':'foam-build42-2-dead-cases.py'}[a.case]
        spec=importlib.util.spec_from_file_location('extra_fixtures',src/'modernization/tests'/fixture_file)
        extra=importlib.util.module_from_spec(spec);spec.loader.exec_module(extra)
        fixture=extra.numeric_fixture if a.case=='folder-numeric' else extra.backend_fixture
        fm,n=fixture(sys.modules[__name__]);selected_fixtures=[(a.case,fm,n)]
    for name,fm,n in selected_fixtures:
        if a.case and a.case != name: continue
        for q in (0,3):
            work=out/(name+f'-Q{q}');work.mkdir();(work/'smoke.fm').write_text(fm)
            prefix=name+f'/Q{q}'
            def execute(label,argv):
                rc,_,_=run(label,argv,work)
                # The deliberate failure proves that the initializer/assertions execute.
                check(prefix+'/'+label,rc!=0 and rc!=125 if name=='negative-execution' else rc==0,n if n else 1)
            rc,_,_=run('ao-write',[root/'bin/aldor',f'-Q{q}','-Fao','smoke.fm'],work);check(prefix+'/AO29-write',rc==0)
            if rc:continue
            rc,_,_=run('ao-read',[root/'bin/aldor','-Q0','-Ffm=decoded.fm','smoke.ao'],work);check(prefix+'/AO29-read',rc==0)
            execute('interpreter',[root/'bin/aldor',f'-Q{q}','-Ginterp','smoke.ao'])
            for compiler, label, legacy in compilers:
                if compiler is None:
                    check(prefix+'/'+label+'-availability', None, reason='optional GCC absent')
                    continue
                profile = '-Qno-musttail' if legacy else source_profile
                rc,_,_=run(label+'-generate',[root/'bin/aldor',f'-Q{q}',profile,'-Fc=generated.c','smoke.ao'],work);check(prefix+'/'+label+'-generate',rc==0)
                if rc:continue
                text=(work/'generated.c').read_text();g=re.search(r'extern FiClos (G_\w+_smoke);',text);v=re.search(r'extern FiSInt (G_\w+_observed);',text)
                if not g or not v:check(prefix+'/'+label+'-entry',False);continue
                (work/'driver.c').write_text('#include "generated.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+g[1]+'->prog->fun)('+g[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return '+v[1]+'==42?0:1;}\n')
                rc,_,_=run(label+'-compile',compiler+['-std=c99','-pedantic-errors','-O2',*(['-fno-inline'] if a.case=='scalar-lowering' else []),'-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work);check(prefix+'/'+label+'-C99',rc==0)
                if rc:continue
                rc,_,_=run(label+'-link',cxx+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','native'],work);check(prefix+'/'+label+'-link',rc==0)
                if rc==0: execute(label+'-execute',[work/'native'])
            shared = os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1' or os.environ.get('ALDOR_TEST_LEVEL','full')=='stress'
            for backend,target,ext,binary in ([('SBCL','common','lsp','sbcl'),('Guile','scheme','scm','guile')] if a.backend=='both' and shared else []):
                rc,_,_=run(backend+'-generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=generated.'+ext,'smoke.ao'],work);check(prefix+'/'+backend+'-generate',rc==0)
                if rc:continue
                if not shutil.which(binary):
                    required=os.getenv('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
                    check(prefix+'/'+backend+'-availability',False if required else None,reason='host runtime absent; assertions not executed')
                    continue
                filename = sbcl_path if backend == 'SBCL' else str
                runtime=json.dumps(filename(root/'lib'/('foam_l.lsp' if backend=='SBCL' else 'foam_s.scm')))
                for mode in ('source','compiled'):
                    if backend=='SBCL':
                        load='(load (compile-file "generated.lsp"))' if mode=='compiled' else '(load "generated.lsp")'
                        driver=f'(load {runtime})\n{load}\n(in-package "FOAM-USER")\n(|CCall| |G-smoke|)\n(assert (= |G-observed| 42))\n'
                        argv=[binary,'--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
                    else:
                        load='(load-compiled (compile-file "generated.scm" #:env (current-module) #:output-file "generated.go"))' if mode=='compiled' else '(load "generated.scm")'
                        driver=f'(use-modules (system base compile))\n(load {runtime})\n{load}\n(|CCall| |G-smoke|)\n(if (not (= |G-observed| 42)) (error "B41.0 result"))\n'
                        argv=[binary,'--no-auto-compile','-s','driver.scm']
                    (work/('driver.'+ext)).write_text(driver);execute(backend+'-'+mode,argv)
    if not a.case or a.case=='separate-source':
        # Ordinary source imports/exports, with independent AO and object files.
        # Hosted Aldor-library bootstrap is not implied by FOAM execution above.
        for q in (0,3):
            work=out/f'separate-source-Q{q}';work.mkdir();prefix=f'separate-source/Q{q}'
            imports='''#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro MB == Bool$Machine
macro SI == SInt$Machine
macro B1 == Bits1$Machine
macro B2 == Bits2$Machine
macro B4 == Bits4$Machine
import { BoolFalse: () -> MB; BoolNot: MB -> MB; SInt1: () -> SI; Halt: SI -> Exit;
 Bits1__Zero: () -> B1; Bits1__Ones: () -> B1; Bits1__Not: B1 -> B1; Bits1__EQ: (B1,B1) -> B1;
 Bits2__Zero: () -> B2; Bits2__Ones: () -> B2; Bits2__Not: B2 -> B2; Bits2__EQ: (B2,B2) -> B1;
 Bits4__Zero: () -> B4; Bits4__Ones: () -> B4; Bits4__Not: B4 -> B4; Bits4__EQ: (B4,B4) -> B1;
} from Builtin;
'''
            provider=imports+'''b41Bool(x: MB): MB == BoolNot(x)
b41B1(x: B1): B1 == Bits1__Not(x)
b41B2(x: B2): B2 == Bits2__Not(x)
b41B4(x: B4): B4 == Bits4__Not(x)
'''
            client=imports+'''#library Provider "provider.ao"
import from Provider
if BoolNot(b41Bool(BoolFalse())) pretend Boolean then Halt(SInt1());
if not (Bits1__EQ(b41B1(Bits1__Ones()), Bits1__Zero()) pretend Boolean) then Halt(SInt1());
if not (Bits2__EQ(b41B2(Bits2__Ones()), Bits2__Zero()) pretend Boolean) then Halt(SInt1());
if not (Bits4__EQ(b41B4(Bits4__Ones()), Bits4__Zero()) pretend Boolean) then Halt(SInt1());
'''
            (work/'provider.as').write_text(provider);(work/'client.as').write_text(client)
            rc,_,_=run('provider',[root/'bin/aldor',f'-Q{q}',source_profile,'-Fao','-Fo','provider.as'],work);check(prefix+'/provider',rc==0)
            if rc:continue
            rc,_,_=run('archive',['ar','cr','libprovider.a','provider.o'],work);check(prefix+'/archive',rc==0)
            rc,_,_=run('client',[root/'bin/aldor',f'-Q{q}',source_profile,'-Fx=client','-laxllib','-Clib=provider','client.as'],work);check(prefix+'/client',rc==0)
            if rc==0:
                rc,_,_=run('native',[work/'client'],work);check(prefix+'/native-values',rc==0,4)
            rc,_,_=run('interpreted',[root/'bin/aldor',f'-Q{q}','-Ginterp','-laxllib','client.as'],work);check(prefix+'/interpreted-values',rc==0,4)
    shared=os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1' or os.environ.get('ALDOR_TEST_LEVEL','full')=='stress'
    report=dict(step='B41.0',results=results,commands=commands,artifact_dir=str(out),
                deferred=[] if a.backend=='both' and shared else ['hosted arithmetic matrix: covered by the shared host sweep; native/interpreter controls executed here'])
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={field:sum(r[key] for r in results.values()) for field,key in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('B41.0 '+str(totals));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))


if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
# foam-division-error-regression.py: Isolated invalid-domain tests for FOAM
# and machine-integer division.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Isolated invalid-domain tests for FOAM and machine-integer division."""
import argparse, importlib.util, json, os, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path

root, src = map(lambda p: Path(p).resolve(), sys.argv[1:3])
parser = argparse.ArgumentParser()
parser.add_argument('--case', action='append')
cli = parser.parse_args(sys.argv[3:])
tests = src / 'modernization/tests'
scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
out = Path(tempfile.mkdtemp(prefix='foam-division-errors-', dir=scratch))
env = dict(os.environ, ALDORROOT=str(root))
cc = shlex.split(env.get('HOST_CC', 'cc'))
cxx = shlex.split(env.get('HOST_CXX', 'c++'))
spec = importlib.util.spec_from_file_location('selector_reg', tests / 'foamc-selector-regression.py')
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

def bits(w, x): return mod.bits(w, x)
def unit(name, args, expected, multiple=False):
    width = 64 if name.startswith('Chain64_') else int(re.search(r'\d+', name).group(0))
    call = f'(BCall {name} ' + ' '.join(f'(Glo {i+1})' for i in range(len(args))) + ')'
    result_count = 3 if name == 'Chain64_DivLoHI' else 2 if multiple else 1
    if result_count > 1:
        locals_ = ' '.join(f'(Decl Bits{width} "r{i}" -1 4)' for i in range(result_count))
        if name == 'Chain64_DivLoHI':
            formats = '(DDecl Multis (Decl Bits64 "q" -1 4) (Decl Bits64 "r" -1 4)) '
            formats += '(DDecl Multis ' + ' '.join(f'(Decl Bits64 "r{i}" -1 4)' for i in range(result_count)) + ')'
        else:
            formats = '(DDecl Multis ' + ' '.join(f'(Decl Bits{width} "r{i}" -1 4)' for i in range(result_count)) + ')'
        fmt = 6 if result_count == 3 else 5
        values = ' '.join(f'(Loc {i})' for i in range(result_count))
        statements = [f'(Set (Values {values}) (MFmt {fmt} {call}))']
    else:
        locals_ = formats = ''; statements = [call]
    decls = '(GDecl Clos "smoke" -1 4 0 Init) ' + ' '.join(
        f'(GDecl Bits{width} "arg{i}" -1 4 0 Foam)' for i in range(len(args)))
    defs = '(Def (Glo 0) (Clos (Env 0) (Const 0))) ' + ' '.join(
        f'(Def (Glo {i+1}) {bits(width, value)})' for i, value in enumerate(args))
    body = ' '.join(statements + ['(Return (Values))'])
    foam = f'(Unit (DFmt (DDecl Globals {decls}) (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv) {formats}) (DDef (Def (Const 0) (Prog 0 2 NOp 0 8192 0 0 0 (DDecl Params) (DDecl Locals {locals_}) (DFluid) (DEnv 4) (Seq {body}))) {defs}))'
    return foam, expected

def run(label, argv, work):
    try: p = subprocess.run(list(map(str, argv)), cwd=work, env=env, capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as e: return 125, '', repr(e)
    (work / (label + '.out')).write_text(p.stdout); (work / (label + '.err')).write_text(p.stderr)
    return p.returncode, p.stdout, p.stderr

cases=[]
for name,args,expected,multiple in [
 ('Chain64_DivStep',(0,1,0),'FOAM-DIVISION-BY-ZERO',True),
 ('Chain64_DivStep',(0,1,1),'FOAM-CHAIN64-DIVSTEP-PRECONDITION',True),
 ('Chain64_DivLoHI',(0,1,0),'FOAM-DIVISION-BY-ZERO',True),
 ('Int16_Quo',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Int32_Rem',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Int64_Div',(7,0),'FOAM-DIVISION-BY-ZERO',True),
 ('Int128_Mod',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Nat16_Div',(7,0),'FOAM-DIVISION-BY-ZERO',True),
 ('Nat32_Quo',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Nat64_Rem',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Nat128_Mod',(7,0),'FOAM-DIVISION-BY-ZERO',False),
 ('Int64_Quo',(1<<63,(1<<64)-1),'FOAM-DIVISION-OVERFLOW',False),
]: cases.append((name,args,expected,multiple))
if cli.case:
    cases = [case for case in cases if case[0] in cli.case]
    if {case[0] for case in cases} != set(cli.case):
        parser.error('unknown or duplicate division error case')

results=[]
def check(case,backend,mode,q,ok,detail):
    results.append(dict(case=case,backend=backend,mode=mode,Q=q,status='PASS' if ok else 'FAIL',detail=detail[-800:]))

for index,(name,args,expected,multiple) in enumerate(cases):
  for q in (0,3):
    work=out/f'{index:02}-{name}-Q{q}'; work.mkdir()
    (work/'smoke.fm').write_text(unit(name,args,expected,multiple)[0])
    rc,so,se=run('ao',[root/'bin/aldor','-Fao','smoke.fm'],work)
    if rc:
      check(name,'compiler','FOAM-parse',q,False,so+se); continue
    rc,so,se=run('interpreter',[root/'bin/aldor',f'-Q{q}','-laxllib','-Ginterp','smoke.ao'],work)
    check(name,'interpreter','isolated-failure',q,rc!=0 and expected in so+se,f'rc={rc}\n{so}{se}')
    rc,so,se=run('c-generate',[root/'bin/aldor',f'-Q{q}','-Fc','smoke.ao'],work)
    code=(work/'smoke.c').read_text() if rc==0 else ''
    closure=re.search(r'extern FiClos (G_\w+_smoke);',code); init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
    if not (rc==0 and closure and init):
      check(name,'C99','generate',q,False,so+se); continue
    (work/'driver.c').write_text(f'#include "smoke.c"\nint main(void){{FiBool ok=0;FiWord exn=0;fiInitialiseFpu();{init[1]}();fiVoidBlock(ok,exn,((void (*)(FiEnv)){closure[1]}->prog->fun)({closure[1]}->env));if(!ok){{fiUnhandledException(exn);return 1;}}return 0;}}\n')
    rc,so,se=run('c-compile',cc+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
    if rc==0: rc,so,se=run('c-link',cxx+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work)
    if rc==0: rc,so,se=run('c-run',[work/'driver'],work)
    check(name,'C99','isolated-failure',q,rc!=0 and expected in so+se,f'rc={rc}\n{so}{se}')
    for backend,target,ext,runtime in [('SBCL','common','lsp','foam_l.lsp'),('Guile','scheme','scm','foam_s.scm')]:
      rc,so,se=run(backend+'-generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=smoke.'+ext,'smoke.ao'],work)
      if rc:
        check(name,backend,'generate',q,False,so+se); continue
      for mode in ('source','compiled'):
        if backend=='SBCL':
          form=f'(load {json.dumps(str(root/"lib"/runtime))})\n'
          form+='(multiple-value-bind (f warnings failure) (compile-file "smoke.lsp") (declare (ignore warnings)) (when failure (error "compile failure")) (load f))\n' if mode=='compiled' else '(load "smoke.lsp")\n'
          form+='(in-package "FOAM-USER")\n(handler-case (progn (|CCall| |G-smoke|) (error "FOAM-UNEXPECTED-RETURN")) (error (e) (let ((s (princ-to-string e))) (if (search '+json.dumps(expected)+' s) (format t "DIVISION-ERROR-PASS~%") (progn (format *error-output* "~A~%" s) (error e))))))\n'
          (work/'driver.lsp').write_text(form); cmd=['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
        else:
          form=f'(use-modules (system base compile))\n(load {json.dumps(str(root/"lib"/runtime))})\n'
          form+='(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n' if mode=='compiled' else '(load "smoke.scm")\n'
          form+='(catch #t (lambda () (|CCall| |G-smoke|) (error "FOAM-UNEXPECTED-RETURN")) (lambda (key . args) (let ((s (format #f "~s" args))) (if (string-contains s '+json.dumps(expected)+') (display "DIVISION-ERROR-PASS\\n") (apply throw key args)))))\n'
          (work/'driver.scm').write_text(form); cmd=['guile','--no-auto-compile','-s','driver.scm']
        rc,so,se=run(backend+'-'+mode,cmd,work)
        check(name,backend,mode+'-isolated-failure',q,rc==0 and 'DIVISION-ERROR-PASS' in so,so+se)

fails=[r for r in results if r['status']=='FAIL']
expected=len(cases)*2*6
incomplete=max(0,expected-len(results))
normalized={}
for index,r in enumerate(results):
    normalized[f"{r['case']}/{r['backend']}/{r['mode']}/Q{r['Q']}/{index}"]=dict(
        passed=int(r['status']=='PASS'),failed=int(r['status']=='FAIL'),skipped=0,
        incomplete=0,reason=r['detail'] if r['status']!='PASS' else '')
if incomplete:
    normalized['missing-executions']=dict(passed=0,failed=0,skipped=0,incomplete=incomplete,
                                            reason='fixture generation prevented downstream backend executions')
encoded=json.dumps(dict(results=normalized),indent=2)+'\n'
(out/'results.json').write_text(encoded)
if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
counts={b:sum(r['status']=='PASS' for r in results if r['backend']==b) for b in ('interpreter','C99','SBCL','Guile')}
print('Division errors: '+' '.join(f'{k}={v} PASS' for k,v in counts.items())+f' FAIL={len(fails)} INCOMPLETE={incomplete}')
print('Artifacts:',out)
raise SystemExit(1 if fails else 0)

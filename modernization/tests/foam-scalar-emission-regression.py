#!/usr/bin/env python3
# foam-scalar-emission-regression.py: Actual Aldor scalar-emission
# selection and bounded hosted bootstrap acceptance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Actual Aldor scalar-emission selection and bounded hosted bootstrap acceptance.

Loads real generated runtime.as support, never replacement initializer closures.
The source tests use existing Machine types and canonical Builtin interfaces.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--jobs',type=int,default=4,help='independent source-fixture workers; use1 for serial')
    ap.add_argument('--q-level',action='append',type=int,choices=(0,1,2,3),help='restrict source fixture optimizer levels')
    ap.add_argument('--case',action='append',choices=('float','integer','boolean','coercion','checked','flo128','flo16','flo-conversions','flo128-int-conversions','flo-bitcasts','flo-minval','flo-classification','flo-minmax-classify','typed-scalars','empty-frame'),help='bounded development selection')
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='scalar-source-emission-',dir=scratch))
    # This existing suite isolates emission, so keep its folder/peephole controls
    # historical. Build 42's separate default suite tests all three real defaults.
    scoped_options='-Qno-cfold-new -Qno-peep-new'
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS=scoped_options)
    work_options={};results={};commands=[];measurements=[]
    started=time.monotonic()
    compiler_hash=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
    q_levels=tuple(sorted(set(a.q_level))) if a.q_level else (0,1,2,3)
    available={b:shutil.which(exe) for b,exe in [('SBCL','sbcl'),('Guile','guile')]}
    def check(name,ok,count=1):results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,args,work):
        argv=list(map(str,args));tick=time.monotonic()
        try:
            run_env=dict(env,ALDORARGS=work_options.get(work,scoped_options))
            p=subprocess.run(argv,cwd=work,env=run_env,input='',capture_output=True,text=True,timeout=180)
        except (OSError,subprocess.TimeoutExpired) as exc:p=subprocess.CompletedProcess(argv,125,'',repr(exc))
        (work/(label+'.out')).write_text(p.stdout);(work/(label+'.err')).write_text(p.stderr)
        commands.append(dict(label=label,argv=argv,cwd=str(work),returncode=p.returncode,seconds=time.monotonic()-tick))
        return p
    def clean(p):return p.returncode==0 and not any(x in p.stdout+p.stderr for x in ('(Error)','(Fatal Error)','Program fault','Unhandled Exception','(Aldor error)'))
    def missing(b,key):
        if available[b]:return False
        required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if b=='SBCL' else 'SCHEME'))=='1'
        results[key]=dict(passed=0,failed=int(required),skipped=int(not required),reason='optional runtime unavailable: '+b)
        return True
    source_cases=[n for n in ('float','integer','boolean','coercion','checked','flo128','flo16','flo-conversions','flo128-int-conversions','flo-bitcasts','flo-minval','flo-classification','flo-minmax-classify','typed-scalars') if not a.case or n in a.case]
    assertion_counts={'float':10,'integer':50,'boolean':29,'coercion':1,'checked':3,'flo128':11,'flo16':31,'flo':8,'flo-minval':2,'typed':2}
    def assertions(work):return 2 if work.name.startswith('flo-minval-') else assertion_counts.get(work.name.split('-')[0],1)
    bootstrap=out/'bootstrap';bootstrap.mkdir();bootstrap_paths={}
    if source_cases:
        for backend,target,ext in [('SBCL','common','lsp'),('Guile','scheme','scm')]:
            if missing(backend,'bootstrap/'+backend+'/availability'):continue
            p=run(backend+'-generate',[root/'bin/aldor','-Q3','-Qno-scalar-emit','-Wruntime','-S'+target,'-Flsp=runtime.'+ext,src/'aldor/lib/libfoam/runtime.as'],bootstrap)
            check('bootstrap/'+backend+'/generation',clean(p))
            if clean(p):bootstrap_paths[backend]=bootstrap/('runtime.'+ext)
    def native(work,q):
        p=run('C99-generate',[root/'bin/aldor',f'-Q{q}','-Fc','smoke.ao'],work);check(work.name+'/C99/generation',clean(p))
        if not clean(p):return
        code=(work/'smoke.c').read_text();clos=re.search(r'extern FiClos (G_\w+_smoke);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
        checked_valid=re.search(r'extern FiClos (G_\w+_smoke__checkedValid(?:__\d+)?);',code) if work.name.startswith('checked-') else None
        checked_overflow=re.search(r'extern FiClos (G_\w+_smoke__checkedOverflow(?:__\d+)?);',code) if work.name.startswith('checked-') else None
        check(work.name+'/C99/driver-symbols',bool(clos and init))
        if work.name.startswith('checked-'):
            check(work.name+'/C99/checked-wrapper-symbols',bool(checked_valid and checked_overflow))
        measurement=dict(case=work.name,C_bytes=len(code.encode()),FOAM_bytes=(work/'source.fm').stat().st_size if (work/'source.fm').exists() else None)
        measurements.append(measurement)
        if not (clos and init):return
        driver='#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+init[1]+'();fiVoidBlock(ok,exn,((void (*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}'
        if work.name.startswith('checked-') and checked_valid and checked_overflow:
            driver+='FiBits32 value=0;FiBits1 valid=0;FiClos cv='+checked_valid[1]+';FiClos co='+checked_overflow[1]+';((void (*)(FiEnv,FiBits32,FiBits32,FiBits32*,FiBits1*))cv->prog->fun)(cv->env,1,1,&value,&valid);if(value!=2||valid!=1)return 2;value=0;valid=1;((void (*)(FiEnv,FiBits32,FiBits32,FiBits32*,FiBits1*))co->prog->fun)(co->env,2147483647u,1,&value,&valid);if(valid!=0)return 3;'
        driver+='return 0;}\n'
        (work/'driver.c').write_text(driver)
        default=out/work.name.replace('-on-Q','-default-Q')
        if default!=work and (default/'driver').is_file() and (default/'smoke.c').read_bytes()==(work/'smoke.c').read_bytes() and (default/'driver.c').read_bytes()==(work/'driver.c').read_bytes():
            # Same run, compiler, headers, libraries, flags and exact C bytes.
            # Still execute every assertion for this independently generated
            # selection; avoid compiling the identical native program twice.
            measurement['native_program_reused_from']=str(default/'driver')
            check(work.name+'/C99/exact-program-reuse',True)
            p=run('C99-execute',[default/'driver'],work);check(work.name+'/C99/execution',clean(p),assertions(work))
            return
        p=run('C99-compile',shlex.split(os.environ.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work);check(work.name+'/C99/compile',clean(p))
        if not clean(p):return
        p=run('C99-link',shlex.split(os.environ.get('HOST_CXX','c++'))+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work);check(work.name+'/C99/link',clean(p))
        if not clean(p):return
        p=run('C99-execute',[work/'driver'],work);check(work.name+'/C99/execution',clean(p),assertions(work))
    def hosted(work,q,backend,compiled,boot=True):
        mode='compiled' if compiled else 'source';key=work.name+'/'+backend+'/'+mode
        if missing(backend,key+'/availability'):return
        if boot and backend not in bootstrap_paths:check(key+'/bootstrap-generated',False);return
        target='common' if backend=='SBCL' else 'scheme';ext='lsp' if backend=='SBCL' else 'scm'
        generated=work/('smoke.'+ext)
        if not generated.exists():
            p=run(backend+'-generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=smoke.'+ext,'smoke.ao'],work);check(work.name+'/'+backend+'/generation',clean(p))
            if not clean(p):return
        if os.environ.get('ALDOR_TEST_SHARED_HOST','1')!='1' and os.environ.get('ALDOR_TEST_LEVEL','full')!='stress':
            return # Native/interpreter plus generated hosted forms still checked here.
        checked_valid=re.search(r'\|G-smoke_checkedValid_[^|]+\|',generated.read_text()) if work.name.startswith('checked-') else None
        checked_overflow=re.search(r'\|G-smoke_checkedOverflow_[^|]+\|',generated.read_text()) if work.name.startswith('checked-') else None
        if work.name.startswith('checked-'):
            check(key+'/checked-wrapper-symbols',bool(checked_valid and checked_overflow))
            if not (checked_valid and checked_overflow):return
        if backend=='SBCL':
            text='(declaim (optimize (safety 3)))\n(load '+json.dumps(str(root/'lib/foam_l.lsp'))+')\n'
            if boot:text+='(load '+json.dumps(str(bootstrap_paths[backend]))+')\n'
            text+='(multiple-value-bind (f warnings failure) (compile-file "smoke.lsp") (declare (ignore warnings)) (when failure (error "fixture compile failure")) (load f))\n' if compiled else '(load "smoke.lsp")\n'
            text+='(in-package "FOAM-USER")\n'
            if not boot:text+='(let ((a (|RNew| |Struct-smoke-5|)) (b (|RNew| |Struct-smoke-5|))) (assert (and (simple-vector-p a) (zerop (length a)) (not (eq a b)))))\n(assert (null (|MakeLevel| unused-empty-builder |Struct-smoke-5|)))\n(assert (boundp (quote |C2-smoke-phantom|)))\n'
            if work.name.startswith('coercion-'):
                text+='(handler-case (progn (|CCall| |G-smoke|) (error "HInt coercion unexpectedly accepted")) (type-error (c) (unless (eql (type-error-datum c) 32768) (error c))))\n(format t "SOURCE EMISSION PASS COERCION REJECTED~%")\n'
            elif work.name.startswith('checked-'):
                text+='(assert (null (multiple-value-list (|CCall| |G-smoke|))))\n'
                text+=f'(multiple-value-bind (value valid) (|CCall| {checked_valid[0]} 1 1) (unless (and (= value 2) (= valid 1)) (error "checked result order/value")))\n'
                text+=f'(multiple-value-bind (ignored valid) (|CCall| {checked_overflow[0]} 2147483647 1) (declare (ignore ignored)) (unless (= valid 0) (error "checked overflow flag")))\n(format t "SOURCE EMISSION PASS CHECKED\u007e%")\n'
            else:text+='(assert (null (multiple-value-list (|CCall| |G-smoke|))))\n(format t "SOURCE EMISSION PASS~%")\n'

            (work/'driver.lsp').write_text(text);argv=[available[backend],'--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
        else:
            text='(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'
            if boot:text+='(load '+json.dumps(str(bootstrap_paths[backend]))+')\n'
            text+='(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n' if compiled else '(load "smoke.scm")\n'
            if not boot:text+='(let ((a (|RNew| |Struct-smoke-5|)) (b (|RNew| |Struct-smoke-5|))) (if (not (and (vector? a) (= (vector-length a) 0) (not (eq? a b)))) (error "empty allocation identity")))\n(if (not (defined? (quote |C2-smoke-phantom|))) (error "missing constant binding"))\n'
            if not boot:text+='(define effects 0)\n(define callbacks 0)\n(defprog ((ensure-callback) ((e |Env|))) () (set! callbacks (+ callbacks 1)) (values))\n(define e (|MakeEnv| nil nil))\n(if (not (null? (|FoamEnvEnsure| nil))) (error "nil environment"))\n(if (not (null? (|FoamEnvEnsure| e))) (error "empty environment info"))\n(define callback (|Clos| nil ensure-callback))\n(|SetEnvInfo| e callback)\n(|FoamEnvEnsure| (begin (set! effects (+ effects 1)) e))\n(if (not (= callbacks 1)) (error "callback count"))\n(if (not (= effects 1)) (error "environment operand count"))\n(if (not (eq? (|EnvInfo| e) callback)) (error "callback changed"))\n'
            if not boot:text+='(if (not (null? (|fiGetDebugVar|))) (error "initial debug variable"))\n(define debug-a (cons 1 2))\n(define debug-b (cons 3 4))\n(|fiSetDebugVar| debug-a)\n(if (not (eq? (|fiGetDebugVar|) debug-a)) (error "debug storage"))\n(|fiSetDebugVar| debug-b)\n(if (not (eq? (|fiGetDebugVar|) debug-b)) (error "debug update"))\n(|fiSetDebugger| 0 debug-a)\n(|fiSetDebugger| 9 debug-b)\n(if (not (eq? (|fiGetDebugger| 0) debug-a)) (error "debug event zero"))\n(if (not (eq? (|fiGetDebugger| 9) debug-b)) (error "debug event nine"))\n(if (not (null? (|fiGetDebugger| 10))) (error "invalid debug event"))\n(|fiSetDebugger| 10 debug-b)\n(if (not (eq? (|fiGetDebugger| 0) debug-a)) (error "invalid event changed state"))\n'
            if work.name.startswith('checked-'):
                text+='(if (not (null? (call-with-values (lambda () (|CCall| |G-smoke|)) list))) (error "fixture result count"))\n'
                text+=f'(call-with-values (lambda () (|CCall| {checked_valid[0]} 1 1)) (lambda (value valid) (if (not (and (= value 2) (= valid 1))) (error "checked result order/value"))))\n'
                text+=f'(call-with-values (lambda () (|CCall| {checked_overflow[0]} 2147483647 1)) (lambda (ignored valid) (if (not (= valid 0)) (error "checked overflow flag"))))\n'
            else:text+='(if (not (null? (call-with-values (lambda () (|CCall| |G-smoke|)) list))) (error "fixture result count"))\n'
            text+='(display "SOURCE EMISSION PASS\\n")\n'
            (work/'driver.scm').write_text(text);argv=[available[backend],'--no-auto-compile','-s','driver.scm']
        p=run(backend+'-'+mode,argv,work)
        diagnostic=backend=='SBCL' and work.name.startswith('coercion-')
        check(key+('/retained-conversion-rejection' if diagnostic else '/execution'),p.returncode==0 and 'SOURCE EMISSION PASS' in p.stdout and (not diagnostic or 'COERCION REJECTED' in p.stdout),assertions(work) if boot else (15 if backend=='Guile' else 4))
    if not a.case or 'empty-frame' in a.case:
        work=out/'empty-frame';work.mkdir();shutil.copyfile(tests/'foam-scalar-emission-empty-frame.fm',work/'smoke.fm')
        p=run('ao',[root/'bin/aldor','-Q0','-Fao','smoke.fm'],work);check('empty-frame/ao',clean(p))
        p=run('interpreter',[root/'bin/aldor','-Q0','-Ginterp','smoke.ao'],work);check('empty-frame/interpreter',clean(p))
        native(work,0)
        for b in ('SBCL','Guile'):
            for compiled in (False,True):hosted(work,0,b,compiled,False)
    source_foam=[]
    required_ops={
        'float':{'Flo32_Add'},
        'integer':{f'{kind}64_{op}' for kind in ('Int','Nat') for op in ('Add','Sub','Mul','EQ','NE','LT','LE','Quo','Rem','Mod')}|{'Bits64_Not','Bits64_And','Bits64_Or','Bits64_Xor'},
        'boolean':{'Bits1_Not','Bits1_And','Bits1_Or','Bits1_EQ','Bits1_NE'},
        'coercion':{'Int64_Add','Bits1_Not'},
        'checked':{'Int32_AddChk'},
        'flo128':{'Flo128_Add','Flo128_Sub','Flo128_Mul','Flo128_Div','Flo128_Sqrt','Flo128_Neg','Flo128_Abs','Flo128_Cmp','Flo128_Next','Flo128_Prev'},
        'flo16':{'Flo16_Add','Flo16_Sub','Flo16_Mul','Flo16_Div','Flo16_Sqrt','Flo16_Neg','Flo16_Abs','Flo16_Cmp','Flo16_EQ','Flo16_NE','Flo16_LT','Flo16_LE','Flo16_GT','Flo16_GE',
                 'Flo16_Next','Flo16_Prev','Flo16_IsZero','Flo16_IsNeg','Flo16_IsPos','Flo16_IsFinite','Flo16_IsInf','Flo16_IsNaN','Flo16_SignBit',
                 'Flo16_Zero','Flo16_One','Flo16_NegZero','Flo16_NegOne','Flo16_MinVal','Flo16_MaxVal','Flo16_Eps','Flo16_MinNorm','Flo16ToFlo32'},
        'flo-conversions':{'Flo32ToFlo16','Flo64ToFlo16','Flo128ToFlo16','Flo128ToFlo32','Flo16ToFlo64','Flo128ToFlo64','Flo16ToFlo128','Flo32ToFlo128','Flo64ToFlo128'},
        'flo128-int-conversions':{f'{kind}{w}ToFlo128' for kind in ('Int','Nat') for w in (16,32,64,128)}|{f'Flo128To{kind}{w}' for kind in ('Int','Nat') for w in (16,32,64,128)},
        'flo-bitcasts':{'Bits16_BitcastFlo16','Flo16_BitcastBits16','Bits32_BitcastFlo32','Flo32_BitcastBits32','Bits64_BitcastFlo64','Flo64_BitcastBits64','Bits128_BitcastFlo128','Flo128_BitcastBits128'},
        'flo-minval':{'Flo32_MinVal','Flo32_Neg','Flo32_Cmp','Flo64_MinVal','Flo64_Neg','Flo64_Cmp'},
        'flo-classification':{'Flo32_IsFinite','Flo32_IsInf','Flo32_IsNaN','Flo32_SignBit','Flo64_IsFinite','Flo64_IsInf','Flo64_IsNaN','Flo64_SignBit'},
        'flo-minmax-classify':{f'Flo{w}_{op}' for w in (16,32,64,128) for op in ('Min','Max','Classify')},
        'typed-scalars':{'Int32_Cmp','Nat64_Cmp','Flo32_Add','Flo32_Cmp','Flo64_Add','Flo64_Cmp','Char32_Valid','Char32_EQ','Char32_NE','Char32_LT','Char32_LE','Bits1_Zero','Bits1_Ones','Bits128_Zero','Bits128_Ones','Int16_Zero','Int128_One','Nat16_Zero','Nat128_One'},
    }
    def new_builtin_names(foam):
        # Canonical BCall names with a family/width prefix; historical names
        # retain their distinct spelling. Numeric conversions deliberately
        # name both source and destination types without an underscore.
        # Reject residual expedient wire nodes.
        return re.findall(r'\(BCall\s+((?:(?:Bits|Int|Nat|Flo|Char|Word|Convert)\d+_[^\s()]+|(?:Int|Nat|Flo)\d+To(?:Int|Nat|Flo)\d+(?:Rnd|Sat|Chk)?))',foam)
    def has_bcall(foam,name):return bool(re.search(r'\(BCall\s+'+re.escape(name)+r'(?:\s|\))',foam))
    def execute_source_case(case):
      for q in q_levels:
        for mode,flags in [('default',[]),('off',['-Qno-scalar-emit']),('on',['-Qscalar-emit'])]:
            work=out/(f'{case}-{mode}-Q{q}');work.mkdir();shutil.copyfile(tests/f'foam-scalar-emission-{case}.as',work/'smoke.as')
            # Preserve selection across AO reading and backend generation too.
            work_options[work]=scoped_options+(' -Qno-scalar-emit' if mode=='off' else '')
            p=run('source',[root/'bin/aldor',f'-Q{q}',*flags,'-Ffm=source.fm','-Fao','smoke.as'],work);check(work.name+'/source-compile',clean(p))
            if not clean(p):continue
            foam=(work/'source.fm').read_text();names=new_builtin_names(foam)
            check(work.name+'/canonical-builtin-representation',not re.search(r'\((?:ScalarOp|BitsOp)(?:\s|\))',foam))
            check(work.name+'/emission-selection',bool(set(names)&required_ops[case]) if (mode!='off' or case in ('checked','flo128','flo16','flo-conversions','flo128-int-conversions','flo-bitcasts','flo-minval','flo-classification','flo-minmax-classify','typed-scalars')) else not names)
            if mode!='off' or case in ('flo128','flo16','flo-conversions','flo128-int-conversions','flo-bitcasts','flo-minval','flo-classification','flo-minmax-classify','typed-scalars'):
                for op in required_ops[case]:check(work.name+'/selector/'+op,op in names)
                if case=='checked':
                    check(work.name+'/two-checked-result-calls',names.count('Int32_AddChk')==2)
                    check(work.name+'/value-first-source-result-type',bool(re.search(r'\(DDecl Multis\s+\(Decl Bits32.*?\)\s+\(Decl Bits1.*?\)\)',foam,re.S)))
            if q==0:
                if case=='float':
                    check(work.name+'/SFloTimes-disposition',('Flo32_Mul' in names and not has_bcall(foam,'SFloTimes')) if mode!='off' else has_bcall(foam,'SFloTimes'))
                    check(work.name+'/unmigrated-SIntPlus',has_bcall(foam,'SIntPlus'))
                if case=='integer':
                    check(work.name+'/unmigrated-general-SInt',has_bcall(foam,'SIntPlus'))
                    check(work.name+'/unmigrated-general-Byte',has_bcall(foam,'SIntLT'))
                    check(work.name+'/unmigrated-legacy-tuple',has_bcall(foam,'SIntDivide') and 'Multis' in foam)
                    check(work.name+'/DFloPlus-disposition',('Flo64_Add' in names and not has_bcall(foam,'DFloPlus')) if mode!='off' else has_bcall(foam,'DFloPlus'))
                if case=='boolean':
                    for op in ('BoolAnd','BoolOr','BoolEQ','BoolNE'):check(work.name+'/unmigrated-general-'+op,has_bcall(foam,op))
                if mode=='default':source_foam.append(work/'source.fm')
            if mode=='on':check(work.name+'/default-FOAM-identical',foam==(out/f'{case}-default-Q{q}'/'source.fm').read_text())
            p=run('ao-read',[root/'bin/aldor','-Q0','-Ffm=roundtrip.fm','smoke.ao'],work)
            roundtrip=(work/'roundtrip.fm').read_text() if clean(p) else ''
            check(work.name+'/AO-canonical-roundtrip',clean(p) and set(new_builtin_names(roundtrip))==set(names) and not re.search(r'\((?:ScalarOp|BitsOp)(?:\s|\))',roundtrip))
            p=run('interpreter',[root/'bin/aldor',f'-Q{q}','-Ginterp','smoke.ao'],work);check(work.name+'/interpreter',clean(p),assertions(work))
            native(work,q)
            if mode=='on' and (work/'smoke.c').exists():check(work.name+'/default-C-identical',(work/'smoke.c').read_bytes()==(out/f'{case}-default-Q{q}'/'smoke.c').read_bytes())
            for backend in ('SBCL','Guile'):
                for compiled in (False,True):hosted(work,q,backend,compiled)
    if a.jobs<1:ap.error('--jobs must be positive')
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for _ in pool.map(execute_source_case,source_cases):pass
    reference=os.environ.get('ALDOR_SCALAR_LEGACY_COMPILER')
    if reference:
        for case in source_cases:
            for q in range(4):
                old=out/f'{case}-reference-Q{q}';old.mkdir()
                shutil.copyfile(tests/f'foam-scalar-emission-{case}.as',old/'smoke.as')
                before=run('reference-source',[reference,f'-Q{q}','-Ffm=source.fm','-Fao','smoke.as'],old)
                check(old.name+'/compile',clean(before))
                after=out/f'{case}-off-Q{q}'
                check(old.name+'/historical-FOAM-unchanged',clean(before) and (old/'source.fm').read_bytes()==(after/'source.fm').read_bytes())
                c=run('reference-C',[reference,f'-Q{q}','-Fc','smoke.ao'],old) if clean(before) else before
                check(old.name+'/historical-C-unchanged',clean(c) and (old/'smoke.c').read_bytes()==(after/'smoke.c').read_bytes())
    source_foam.sort(key=str)
    if source_cases:
      for q in range(4):
        for mode,flags in [('off',['-Qno-scalar-emit']),('on',['-Qscalar-emit'])]:
            work=out/f'reject-{mode}-Q{q}';work.mkdir();shutil.copyfile(tests/'foam-scalar-emission-reject.as',work/'smoke.as')
            p=run('reject',[root/'bin/aldor',f'-Q{q}',*flags,'-Fao','smoke.as'],work)
            check(work.name+'/source-type-rejection',p.returncode!=0 and '(Error)' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr and not (work/'smoke.ao').exists())
      if source_foam:
        direct=out/'actual-source-passes.json';direct_env=env.copy();direct_env['ALDOR_PRIMITIVE_RESULT_FILE']=str(direct)
        argv=[sys.executable,str(tests/'foam-scalar-emission-unit.py'),str(root),str(src)]
        for path in source_foam:argv+=['--source-foam',str(path)]
        p=subprocess.run(argv,env=direct_env,input='',capture_output=True,text=True,timeout=180)
        (out/'actual-source-passes.out').write_text(p.stdout);(out/'actual-source-passes.err').write_text(p.stderr)
        commands.append(dict(label='actual-source-pass-evidence',argv=argv,cwd=str(Path.cwd()),returncode=p.returncode))
        check('actual-source-passes/runner',p.returncode==0 and direct.exists() and bool(json.loads(direct.read_text()).get('results')))
        if direct.exists():
            for name,value in json.loads(direct.read_text())['results'].items():results['actual-source-passes/'+name]=value
    check('installed-Scheme-runtime-source-matched',(root/'lib/foam_s.scm').read_bytes()==(src/'aldor/lib/libfoam/foam_s.scm').read_bytes())
    check('compiler-stable',hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()==compiler_hash)
    shared=os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1' or os.environ.get('ALDOR_TEST_LEVEL','full')=='stress'
    report=dict(results=results,commands=commands,measurements=measurements,source_foam=[str(p) for p in source_foam],compiler_sha256=compiler_hash,seconds=time.monotonic()-started,artifact_dir=str(out),deferred=[] if shared else ['shared hosted source/compiled execution; native/interpreter and hosted generation retained'])
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r.get(f,0) for r in results.values()) for k,f in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]}
    print('Scalar source emission: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))

if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
# foam-build43-2-regression.py: Build43.2: target/ABI separation and proved
# Boolean transport canonicalization.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build43.2: target/ABI separation and proved Boolean transport canonicalization."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import struct
import subprocess
import sys
import tempfile


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root',type=Path);parser.add_argument('source_root',type=Path)
    args=parser.parse_args();sys.dont_write_bytecode=True;root=args.build_root.resolve();src=args.source_root.resolve()
    tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build43-2-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1')
    results={};commands=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(label,argv,work=out,extra=None):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work,env=dict(env,**(extra or {})),capture_output=True,text=True,timeout=180)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as error:rc,so,se=125,'',repr(error)
        (work/(label+'.out')).write_text(so);(work/(label+'.err')).write_text(se)
        commands.append(dict(label=label,argv=argv,cwd=str(work),exit=rc))
        return rc,so,se
    cxx=shlex.split(env.get('HOST_CXX','c++'));cc=shlex.split(env.get('HOST_CC','cc'))
    probe=out/'probe'
    rc,_,se=run('build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'build43-2-probe.cpp',root/'lib/libascomp.a','-lm','-lz','-o',probe])
    check('probe/build',rc==0,reason=se[-1200:])
    if rc:return 1
    rc,so,_=run('emission-unit',[probe,'--unit']);match=re.search(r'EMISSION CHECKS (\d+) PASS 0 FAIL',so)
    check('emission/proved-and-unproved-boundaries',rc==0 and bool(match),int(match[1]) if match else 1,so)
    cases=load('b43_cases',tests/'foam-b41-2-cases.py')
    read=load('b43_foam',tests/'foam-nonassoc-backend-regression.py').read_foam
    def walk(x):
        if isinstance(x,list):
            yield x
            for y in x:yield from walk(y)
    def assigned(path):
        tree=read(path.read_text());return next(n[2] for n in walk(tree) if n[:1]==['Set'] and n[1][:2]==['Glo','1'])
    def literal(node,tag,value):
        if node[:1]!=[tag]:return False
        if tag in ('SFlo','DFlo'):return float(node[1].replace('s','e'))==value
        return int(node[1])==value
    def arr(text):return '(Arr Char '+' '.join(str(ord(c)) for c in text)+' 0)'
    def hash32(a,b):
        n=((a^b)*16777619)&0xffffffff
        return n if n<0x80000000 else n-(1<<32)
    chain=hash32(32236,hash32(813025748,hash32(813025748,51489085)))
    fixtures=[('hash','(BCall AldorHash32Combine (SInt 142471813) (SInt 703812620))','SInt',1552951723),
      ('hash-chain','(BCall AldorHash32Combine (SInt 32236) (BCall AldorHash32Combine (SInt 813025748) (BCall AldorHash32Combine (SInt 813025748) (SInt 51489085))))','SInt',chain),
      ('condition','(BCall SIntIsZero (Cast SInt (Bits32 0 0 0 0)))','Bool',1),
      ('exact-SFlo','(BCall ArrToSFlo '+arr('1.5')+')','SFlo',1.5),
      ('exact-DFlo','(BCall ArrToDFlo '+arr('-2.5')+')','DFlo',-2.5),
      ('exact-SInt','(BCall ArrToSInt '+arr('123')+')','SInt',123)]
    # Probe the configured native system name, not the C++ host's sizeof(long).
    tiny=out/'tiny.fm';tiny.write_text(cases.unit(fixtures[0][1],['SInt']))
    rc,so,_=run('native-name',[probe,'macOSX',tiny,out/'tiny-output.fm','fold'])
    native=re.search(r'^NATIVE (\S+)$',so,re.M)
    check('target/native-name',rc==0 and bool(native))
    native_name=native[1] if native else 'unavailable'
    rc,so,_=run('native-facts',[probe,native_name,tiny,out/'native.fm','fold'])
    match=re.search(r'^TARGET (\d+) (\d+) (\d+) (\d+)$',so,re.M)
    native_facts=tuple(map(int,match.groups())) if match else None
    check('target/native-facts-readable',rc==0 and native_facts is not None)
    native64=native_facts==(64,64,64,1)
    if sys.platform == 'cygwin':
        check('target/cygwin-native', native_name == 'win64cygwin')
    rc, cygwin, _ = run('win64cygwin', [probe, 'win64cygwin', tiny,
                                       out/'win64cygwin.fm', 'fold'])
    check('target/win64cygwin/scalars',
          rc == 0 and 'TARGET 64 64 64 1' in cygwin.splitlines())
    for key, value in [('pointer-bits', '64'), ('box-bits', '64'),
                       ('box-representation', 'native')]:
        check('target/win64cygwin/' + key,
              f'CAPABILITY foam-{key} {value}' in cygwin.splitlines())
    if sys.platform.startswith('linux') and struct.calcsize('P') == struct.calcsize('l') == 8:
        check('target/linux-lp64', native_name == 'linux64' and native64)
        for key, value in [('pointer-bits', '64'), ('box-bits', '64'), ('box-representation', 'native')]:
            check('target/linux64/' + key, f'CAPABILITY foam-{key} {value}' in so.splitlines())
        rc, legacy, _ = run('legacy-linux', [probe, 'linux', tiny, out/'linux.fm', 'fold'])
        check('target/explicit-linux', rc == 0 and 'TARGET 0 0 0 0' in legacy.splitlines())
    for cfg in (native_name,'fortran-cmplx-void','fortran-cmplx-struct'):
        for name,expr,tag,value in fixtures:
            work=out/(cfg+'-'+name);work.mkdir();(work/'input.fm').write_text(cases.unit(expr,[tag]))
            rc,so,se=run('fold',[probe,cfg,'input.fm','folded.fm','fold'],work)
            check(cfg+'/'+name+'/audit',rc==0 and 'AUDIT 1' in so,reason=se[-1200:])
            match=re.search(r'^TARGET (\d+) (\d+) (\d+) (\d+)$',so,re.M)
            check(cfg+'/'+name+'/same-native-facts',bool(match) and tuple(map(int,match.groups()))==native_facts)
            if not native64:
                results[cfg+'/'+name+'/native64-scope']=dict(passed=0,failed=0,skipped=1,reason='Native64 ASCII facts unavailable; explicit model tests remain required')
                continue
            folded=rc==0 and literal(assigned(work/'folded.fm'),tag,value)
            check(cfg+'/'+name+'/exact-value',folded)
            # Exercise the resulting real C, in the same selected ABI profile.
            if not folded:continue
            rc,_,se=run('C99-generate',[root/'bin/aldor','-Nsys='+cfg,'-Q0','-Fc=smoke.c','folded.fm'],work)
            check(cfg+'/'+name+'/C99-generation',rc==0,reason=se[-1200:])
            if rc:continue
            code=(work/'smoke.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
            clos=re.search(r'extern FiClos (G_\w+_smoke);',code);answer=re.search(r'extern Fi\w+ (G_\w+_answer0);',code)
            check(cfg+'/'+name+'/C99-transport',bool(init and clos and answer))
            if not (init and clos and answer):continue
            (work/'driver.c').write_text('#include "smoke.c"\nint main(void){fiInitialiseFpu();'+init[1]+'();((void(*)(FiEnv))'+clos[1]+'->prog->fun)('+clos[1]+'->env);return '+answer[1]+' == '+repr(value)+' ? 0 : 1;}\n')
            rc,_,se=run('C99-compile',cc+['-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
            check(cfg+'/'+name+'/C99-compile',rc==0,reason=se[-1200:])
            if rc:continue
            rc,_,se=run('C99-link',cxx+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','driver'],work)
            check(cfg+'/'+name+'/C99-link',rc==0,reason=se[-1200:])
            if rc==0:check(cfg+'/'+name+'/C99-execute',run('C99-execute',[work/'driver'],work)[0]==0)
    # The constant is a branch operand, not only an unused calculated value.
    branch=cases.unit('(SInt 42)',['SInt']).replace('(Prog 0 0 NOp','(Prog 0 1 NOp',1)
    branch=branch.replace('(Seq (Set','(Seq (If (BCall SIntIsZero (Cast SInt (Bits32 0 0 0 0))) 0) (BCall Halt (SInt 115)) (Label 0) (Set',1)
    for cfg in (native_name,'fortran-cmplx-void','fortran-cmplx-struct'):
        for q in ('0','3'):
            work=out/(cfg+'-branch-Q'+q);work.mkdir();(work/'input.fm').write_text(branch)
            rc,so,se=run('branch',[probe,cfg,'input.fm','output.fm','pipeline',q],work)
            check(cfg+'/branch-Q'+q+'/audit',rc==0 and 'AUDIT 1' in so,reason=so+se)
            if rc or not native64:continue
            tree=read((work/'output.fm').read_text());nodes=list(walk(tree))
            retained=any(node[:1]==['If'] for node in nodes)
            check(cfg+'/branch-Q'+q+'/condition',retained==(q=='0'))
            if q=='3':check(cfg+'/branch-Q3/no-unreachable-trap',not any(node[:2]==['BCall','Halt'] for node in nodes))
    policy=out/'policy.conf'
    policy.write_text(f'''[{native_name}]
foam-word-bits=64
foam-sint-bits=64
foam-float-bits=64
foam-char-ascii=true
cc-name=must-not-leak
[abi]
foam-target=native
fortran-cmplx-fns=return-void
fortran-name-scheme=underscore
[explicit32]
inherit=abi
foam-word-bits=32
foam-sint-bits=32
[redirect32]
inherit=abi
foam-target=word32
[word32]
foam-word-bits=32
foam-sint-bits=32
foam-float-bits=64
foam-char-ascii=true
[partial]
inherit=abi
foam-sint-bits=32
foam-char-ascii=false
[explicit-unknown]
inherit=abi
foam-sint-bits=unknown
[default]
foam-word-bits=16
foam-sint-bits=16
foam-float-bits=16
foam-char-ascii=false
cc-name=default-compiler
''')
    for cfg,facts in [('abi',(64,64,64,1)),('explicit32',(32,32,64,1)),('redirect32',(32,32,64,1)),('partial',(64,32,64,0)),('explicit-unknown',(64,0,64,1))]:
        rc,so,se=run('model-'+cfg,[probe,cfg,tiny,out/(cfg+'.fm'),'fold','3',policy])
        match=re.search(r'^TARGET (\d+) (\d+) (\d+) (\d+)$',so,re.M)
        check('model/'+cfg+'/facts',rc==0 and bool(match) and tuple(map(int,match.groups()))==facts,reason=so+se)
        check('model/'+cfg+'/ABI-preserved','PROFILE fortran-cmplx-fns return-void' in so and 'PROFILE fortran-name-scheme underscore' in so)
        check('model/'+cfg+'/compiler-policy-preserved','PROFILE cc-name default-compiler' in so)
        if facts[1]>=32:check('model/'+cfg+'/exact-hash',literal(assigned(out/(cfg+'.fm')),'SInt',1552951723))
        else:check('model/'+cfg+'/unknown-width-refused','REFUSE target-width-required' in so)
    unknown=out/'unknown.conf';unknown.write_text('[unknown]\n[unresolved]\nfoam-target=absent-target\n[default]\n')
    for cfg in ['unknown','unresolved']:
        rc,so,_=run('unknown-'+cfg,[probe,cfg,tiny,out/(cfg+'.fm'),'fold','3',unknown])
        check('model/'+cfg+'/no-host-fallback',rc==0 and 'TARGET 0 0 0 0' in so and 'REFUSE target-width-required' in so)
    for label,expr,refusal in [('inexact','(BCall ArrToSFlo '+arr('0.1')+')','floating-semantics-not-proved'),('overflow','(BCall ArrToSInt '+arr('9223372036854775808')+')','preconditions-not-proved')]:
        work=out/label;work.mkdir();(work/'input.fm').write_text(cases.unit(expr,['SFlo' if label=='inexact' else 'SInt']))
        rc,so,_=run('refusal',[probe,native_name,'input.fm','output.fm','fold'],work)
        # Exact refusal spelling is exported by the shared evaluator.
        check(label+'/retained',rc==0 and assigned(work/'output.fm')[:1]==['BCall'])
        check(label+'/reason',('REFUSE floating' if label=='inexact' else 'REFUSE precondition') in so,reason=so)
    # Run actual backend source and compiled execution through the existing harness.
    child=out/'backend-semantics.json'
    rc,so,se=run('backend-semantics',[sys.executable,tests/'foam-hosted-scalar-regression.py',root,src,'--case','emission-bool-roundtrip','--q-level','0','--q-level','3'],extra={'ALDOR_PRIMITIVE_RESULT_FILE':str(child)})
    if child.is_file():
        data=json.loads(child.read_text());counts={k:sum(v.get(k,0) for v in data['results'].values()) for k in ['passed','failed','skipped','incomplete']}
        check('emission/four-backend-execution',rc==0 and counts['failed']==0 and counts['incomplete']==0,counts['passed'],reason=so[-1500:]+se[-1000:])
        if counts['skipped']:results['emission/backend-skips']=dict(passed=0,failed=0,skipped=counts['skipped'],reason='See retained backend report')
    else:check('emission/four-backend-execution',False,reason=so[-1500:]+se[-1000:])
    total={k:sum(v[k] for v in results.values()) for k in ['passed','failed','skipped']}
    report=dict(results=results,counts=total,commands=commands,artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build43.2',total,'artifacts',out,flush=True)
    return int(bool(total['failed']))

if __name__=='__main__':raise SystemExit(main())

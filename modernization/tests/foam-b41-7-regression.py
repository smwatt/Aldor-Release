#!/usr/bin/env python3
# foam-b41-7-regression.py: B41.7 — full-width carry semantics and native
# primitive implementation checks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7 — full-width carry semantics and native primitive implementation checks."""
import argparse,importlib.util,json,os,re,shlex,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import source_calling_flag

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build_root',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--quick',action='store_true');a=p.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.7-',dir=scratch))
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');cc=shlex.split(env.get('HOST_CC','/usr/bin/clang'));results={};commands=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name+': '+reason,flush=True)
    def run(name,argv,work=out,input=None):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=work,env=env,text=True,input=input,capture_output=True,timeout=300);commands.append(dict(name=name,argv=argv,cwd=str(work),exit=p.returncode));(work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr);return p
    cflags=['-std=c99','-O3','-I'+str(src/'aldor/src'),'-I'+str(root/'include')]
    p=run('carry-oracle-build',cc+cflags+[src/'modernization/tests/foam-b41-7-carry.c','-L'+str(root/'lib'),'-lfoam','-lm','-o',out/'carry']);check('carry/build',p.returncode==0,reason=p.stderr[-1500:])
    if not p.returncode:
        p=run('carry-oracle',[out/'carry']);m=re.search(r'(\d+) Chain64 checks passed',p.stdout);check('carry/full-width-oracle-and-external-ABI',p.returncode==0 and bool(m),int(m[1])if m else 1,reason=p.stderr[-1500:])
    # Same public adapter used by generated code. No forced inlining or target-
    # specific arithmetic; ordinary downstream optimization must see the kernel.
    (out/'adapter.c').write_text('#include "foam_c.h"\n'
        'void addstep(FiBits64 c,FiBits64 a,FiBits64 b,FiBits64 *l,FiBits64 *h){foamc_Chain64_AddStep(c,a,b,l,h);}\n'
        'void substep(FiBits64 c,FiBits64 a,FiBits64 b,FiBits64 *l,FiBits64 *h){foamc_Chain64_SubStep(c,a,b,l,h);}\n')
    p=run('adapter-build',cc+cflags+['-c','adapter.c','-o','adapter.o']);check('carry/adapter-build',p.returncode==0,reason=p.stderr[-1500:])
    if not p.returncode:
        p=run('adapter-undefined',['nm','-u','adapter.o']);check('carry/no-outlined-arithmetic-kernels',p.returncode==0 and not re.search(r'foamc_word_(add|sub)step',p.stdout),reason=p.stdout+p.stderr)
    for header in ('foamc_core.h','foamc_adapter.h'):
        check('installed/'+header,(root/'include'/header).read_bytes()==(src/'aldor/src'/header).read_bytes())
    # Exercise the actual compiler binding and generated C at both FOAM levels.
    # The input parameters prevent constant folding from hiding missing lowering.
    shutil.copyfile(src/'lib/axllib/src/machine-new.as',out/'machine-new.as')
    shutil.copyfile(src/'modernization/tests/machine-new/nat-relations.as',out/'nat-relations.as')
    shutil.copyfile(src/'modernization/tests/foam-b41-7-relations.c',out/'relations-driver.c')
    call = source_calling_flag()
    p=run('machine-module',[root/'bin/aldor',call,'-laxllib','-Q3','-Qcfold-new','-Qpeep-new','-Fao','-Fc','machine-new.as'])
    check('relations/module',p.returncode==0,reason=p.stdout[-1000:]+p.stderr[-1000:])
    if not p.returncode:
        for q in (0,3):
            p=run('relations-Q'+str(q),[root/'bin/aldor',call,'-laxllib','-Q'+str(q),'-Qcfold-new','-Qpeep-new','-Fc','-Ffm','nat-relations.as'])
            check('relations/Q'+str(q)+'/compile',p.returncode==0,reason=p.stdout[-1000:]+p.stderr[-1000:])
            if p.returncode:continue
            code=(out/'nat-relations.c').read_text()
            check('relations/Q'+str(q)+'/direct',not re.search(r'foamc_Nat(?:16|32|64)_(?:EQ|NE|LT|LE|GT|GE)\(',code))
            p=run('relations-link-Q'+str(q),cc+cflags+['nat-relations.c','machine-new.c','relations-driver.c','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','relations'])
            check('relations/Q'+str(q)+'/link',p.returncode==0,reason=p.stderr[-1500:])
            if p.returncode:continue
            p=run('relations-execute-Q'+str(q),[out/'relations']);m=re.search(r'(\d+) unsigned relation checks passed',p.stdout)
            check('relations/Q'+str(q)+'/values',p.returncode==0 and bool(m),int(m[1])if m else 1,reason=p.stdout+p.stderr)
        spec=importlib.util.spec_from_file_location('b417oracle',src/'modernization/tests/foam-b41-7-mini-oracle.py')
        oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
        expected=oracle.write_cases(out/'long-cases.txt')
        (out/'long-oracle.json').write_text(json.dumps(expected,indent=2))
        for q in (0,3):
            work=out/('mini-Q'+str(q));work.mkdir()
            shutil.copyfile(src/'modernization/tests/machine-new/mini-core.as',work/'mini-core.as')
            shutil.copyfile(src/'modernization/tests/machine-new/mini-bigint.as',work/'mini-bigint.as')
            shutil.copyfile(src/'modernization/tests/machine-new/mini-b41-7-client.as',work/'client.as')
            shutil.copyfile(src/'modernization/tests/foam-b41-7-mini-driver.c',work/'driver.c')
            opts=[call,'-laxllib','-Q'+str(q),'-Qcfold-new','-Qpeep-new']+(['-Qinline-all','-Qscalar-emit']if q==3 else [])
            good=True
            for stem in ('mini-core','mini-bigint','client'):
                p=run(stem+'-generate',[root/'bin/aldor',*opts,'-WTr+gf','-Fao','-Fc','-Ffm',stem+'.as'],work)
                check('mini/Q'+str(q)+'/'+stem+'/compile',p.returncode==0,reason=p.stdout[-1000:]+p.stderr[-1000:]);good=good and p.returncode==0
                marker='*** Result of genfoam:\n'
                if stem in ['mini-core','mini-bigint'] and marker in p.stdout:(work/(stem+'.before.fm')).write_text(p.stdout.split(marker,1)[1])
            if not good:continue
            p=run('link',cc+cflags+['mini-core.c','mini-bigint.c','client.c','driver.c','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','mini'],work)
            check('mini/Q'+str(q)+'/link',p.returncode==0,reason=p.stderr[-1500:])
            if p.returncode:continue
            p=run('execute',[work/'mini'],work,input=(out/'long-cases.txt').read_text());m=re.search(r'(\d+) long MiniBigInt checks passed',p.stdout)
            correct=p.returncode==0 and bool(m) and int(m[1])==expected['expected_checks']
            check('mini/Q'+str(q)+'/long-values',correct,expected['expected_checks'],reason=p.stdout+p.stderr)
            shutil.copyfile(src/'modernization/tests/machine-new/aggregate-loops.as',work/'aggregate-loops.as')
            shutil.copyfile(src/'modernization/tests/foam-b41-7-aggregate-driver.c',work/'aggregate-driver.c')
            p=run('aggregate-generate',[root/'bin/aldor',*opts,'-Fao','-Fc','-Ffm','aggregate-loops.as'],work)
            check('aggregates/Q'+str(q)+'/compile',p.returncode==0,reason=p.stdout+p.stderr)
            if p.returncode:continue
            p=run('aggregate-link',cc+cflags+['aggregate-driver.c','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','aggregates'],work)
            check('aggregates/Q'+str(q)+'/link',p.returncode==0,reason=p.stderr[-1500:])
            if p.returncode:continue
            for family in ('Arr','Gar','Het','Pair'):
                for n,rounds,seed in ((0,0,0),(1,1,1),(2,5,19),(257,7,23),(31,97,10000)):
                    name=family+'-'+str(n)+'-'+str(rounds)
                    p=run(name,[work/'aggregates',family,n,rounds,seed],work)
                    check('aggregates/Q'+str(q)+'/'+name,p.returncode==0,reason=p.stdout+p.stderr)
            shutil.copyfile(src/'modernization/tests/machine-new/het-format-shapes.as',work/'het-format-shapes.as')
            shutil.copyfile(src/'modernization/tests/foam-b41-7-het-shapes.c',work/'het-shapes.c')
            p=run('het-shapes-generate',[root/'bin/aldor',*opts,'-Fao','-Fc','-Ffm=het-shapes.fm','het-format-shapes.as'],work)
            check('Het/Q'+str(q)+'/shape-compile',p.returncode==0,reason=p.stdout+p.stderr)
            if p.returncode:continue
            p=run('het-shapes-link',cc+cflags+['het-shapes.c','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','het-shapes'],work)
            check('Het/Q'+str(q)+'/shape-link',p.returncode==0,reason=p.stderr[-1500:])
            if not p.returncode:
                p=run('het-shapes-execute',[work/'het-shapes'],work)
                check('Het/Q'+str(q)+'/shape-values-and-effects',p.returncode==0 and '13 Het shape/value/evaluation checks passed' in p.stdout,13,reason=p.stdout+p.stderr)
    payload=dict(step='B41.7',artifact=str(out),root=str(root),commands=commands,results=results,counts={k:sum(r[k]for r in results.values())for k in('passed','failed','skipped')});(out/'results.json').write_text(json.dumps(payload,indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(payload,indent=2))
    print('B41.7 '+str(payload['counts'])+' artifacts '+str(out),flush=True);return bool(payload['counts']['failed'])
if __name__=='__main__':raise SystemExit(main())

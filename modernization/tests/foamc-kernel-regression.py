#!/usr/bin/env python3
# foamc-kernel-regression.py: Required shared C99 kernel, independent
# numerical oracles and installed ABI.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Required shared C99 kernel, independent numerical oracles and installed ABI."""
import argparse,json,os,re,shlex,subprocess,sys,tempfile
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='foamc-kernel-',dir=scratch))
    results={};commands=[];cc=shlex.split(os.environ.get('HOST_CC','cc'));cxx=shlex.split(os.environ.get('HOST_CXX','c++'))
    def check(name,ok,count=1):results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(label,args,cwd=out):
        args=list(map(str,args));p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=240)
        (cwd/(label+'.out')).write_text(p.stdout);(cwd/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=args,cwd=str(cwd),returncode=p.returncode));return p
    flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-I'+str(src/'aldor/src')]
    objects=[]
    for stem in ('foamc_core','foamc_dispatch'):
        obj=out/(stem+'.o');p=run(stem,cc+flags+['-c',src/'aldor/src'/(stem+'.c'),'-o',obj]);check(stem+'/C99-build',p.returncode==0);objects.append(obj)
    shared=out/('kernel.dylib' if sys.platform=='darwin' else 'kernel.so')
    p=run('shared',cc+(['-dynamiclib'] if sys.platform=='darwin' else ['-shared'])+objects+['-lm','-o',shared]);check('oracle-library',p.returncode==0)
    if p.returncode==0:
        for name in ('differential','extended','conversions'):
            p=run(name,[sys.executable,tests/('foamc-kernel-'+name+'.py'),shared]);match=re.search(r'PASS (\d+)',p.stdout);check(name,p.returncode==0 and match is not None,int(match[1]) if match else 1)
        fenv=tests/'foamc-kernel-fenv.c';binary=out/'fenv-conversions'
        p=run('fenv-build',cc+['-std=c99','-O2','-frounding-math','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src/'aldor/src'),fenv,*objects,'-lm','-o',binary]);check('fenv-build',p.returncode==0)
        if p.returncode==0:
            p=run('fenv', [binary]);match=re.search(r'PASS (\d+)',p.stdout);check('fenv-runtime-independence',p.returncode==0 and match is not None,int(match[1]) if match else 1)
        for name,compiler,std in [('computation-widths',cc,'c99'),('cross-backend',cc,'c99'),('other-inlines',cc,'c99'),('division-status',cc,'c99'),('division-status-cpp',cxx,'c++20'),('backend-smoke',cxx,'c++20')]:
            file=tests/('foamc-kernel-'+name+('.cpp' if std=='c++20' else '.c'));binary=out/name
            p=run(name+'-build',compiler+['-std='+std,'-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src/'aldor/src'),file]+objects+['-lm','-o',binary]);check(name+'/build',p.returncode==0)
            if p.returncode==0:
                p=run(name,[binary]);match=re.search(r'PASS (\d+)',p.stdout);check(name+'/run',p.returncode==0,int(match[1]) if match else 1)
    # Substantial B50 compiler components are independently registered in
    # primitive-regressions.py. Keep this unit's numerical/installed-ABI checks
    # self-contained: a timeout in another component cannot erase their receipt.
    # Deliberately outside the source tree, include only the installed closure.
    work=out/'installed';work.mkdir()
    smoke='''#include "foam_c.h"
int main(void) {
 FiBits128 a={UINT64_C(0xffffffffffffffff),1},b={3,0};
 foamc_arithmetic_result r;
 if(foamc_i32_add(UINT32_MAX,1,FOAMC_UNSIGNED,FOAMC_WRAP).value!=0)return 1;
 if(foamc_b4_not(3)!=12)return 2;
 if(foamc_integer_mul(a,b,128,FOAMC_UNSIGNED,FOAMC_WRAP,&r)!=FOAMC_OK)return 3;
 if(r.value.lo!=UINT64_MAX-2 || r.value.hi!=5)return 4;
 if(!foamc_char32_valid(0x10ffff) || foamc_char32_valid(0xd800))return 5;
 return 0;
}\n'''
    for lang,compiler in [('c99',cc),('c++20',cxx)]:
        file=work/('smoke.cpp' if lang=='c++20' else 'smoke.c');file.write_text(smoke)
        for lib in ('libascomp','libfoam','libfoam-debug'):
            binary=work/(lib+'-'+lang);p=run(lib+'-'+lang,compiler+['-std='+lang,'-Wall','-Wextra','-Werror','-pedantic','-I'+str(root/'include'),file,root/'lib'/(lib+'.a'),'-lm','-o',binary],work);check('installed/'+lib+'/'+lang+'/link',p.returncode==0)
            if p.returncode==0:check('installed/'+lib+'/'+lang+'/run',run('run-'+lib+'-'+lang,[binary],work).returncode==0)
    report=dict(results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[v] for r in results.values()) for k,v in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped')]};print('FOAM C kernel: '+' '.join(f'{k}={v}' for k,v in totals.items()));print('Artifacts: '+str(out));return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())

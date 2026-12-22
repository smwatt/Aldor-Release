#!/usr/bin/env python3
# foam-build42-3-fortran-regression.py: Build42.3: Foreign Fortran wrappers
# capture callable bindings, not outer Locs.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.3: Foreign Fortran wrappers capture callable bindings, not outer Locs."""
import argparse,json,os,re,shlex,shutil,subprocess,tempfile
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-3-fortran-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PYTHONDONTWRITEBYTECODE='1',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);results={};commands=[]
    def check(k,ok,why=''):results[k]=dict(passed=int(ok),failed=int(not ok),skipped=0,reason=why)
    def run(label,argv,w):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=120);(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr);commands.append(dict(argv=argv,cwd=str(w),exit=p.returncode));return p
    cc=shlex.split(env.get('HOST_CC',env.get('ALDOR_CC','cc')))
    # The synthetic generation profile has no native cc-opts inheritance.
    # Its end-to-end control must request the promised C99 dialect explicitly.
    gcc=shutil.which('gcc-mp-15') or shutil.which('gcc-15') or shutil.which('gcc-mp-14')
    for name,flags in [('Q0',['-Q0','-Qno-inline']),('Q2',['-Q2']),('Q3-no-inline',['-Q3','-Qno-inline']),('historical',['-Q3','-Qno-inline','-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
        w=out/name;w.mkdir();shutil.copy2(tests/'build42-3-fortran-export.as',w/'smoke.as')
        p=run('probe-build',cc+['-std=c99','-I'+str(root/'include'),'-c',tests/'build42-3-fortran-probe.c','-o','probe.o'],w);check(name+'/probe-build',p.returncode==0,p.stderr[-1000:])
        if p.returncode:continue
        p=run('compile',[root/'bin/aldor',*flags,'-Qno-musttail','-Nsys=fortran-cmplx-void','-Cargs=-std=c99','-Ccc='+cc[0],'-laxllib','-Ffm','-Fc','-Fx=program','smoke.as','probe.o'],w);check(name+'/compile',p.returncode==0,(p.stdout+p.stderr)[-1500:])
        if p.returncode:continue
        p=run('execute',[w/'program'],w);check(name+'/integer-and-complex-call-layout',p.returncode==0 and p.stdout=='42\n' and not p.stderr,p.stdout+p.stderr)
        for label,compiler in [('GCC',gcc),('Clang',shutil.which('clang'))]:
            if not compiler:results[name+'/'+label+'/availability']=dict(passed=0,failed=0,skipped=1,reason='optional compiler absent');continue
            p=run(label+'-C99',[compiler,'-std=c99','-I'+str(root/'include'),'-fsyntax-only','smoke.c'],w);check(name+'/'+label+'/C99',p.returncode==0,p.stderr[-1500:])
    counts={k:sum(r[k] for r in results.values()) for k in ['passed','failed','skipped']};data=dict(step='Build42.3',counts=counts,results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.3 Fortran export',counts,'artifacts',out);return int(bool(counts['failed']))
if __name__=='__main__':raise SystemExit(main())

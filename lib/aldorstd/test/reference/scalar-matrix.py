"""Focused Q0/Q3 validation; continue independent cases after an actual failure."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
supported="--supported" in sys.argv
base=Path(__file__).resolve().parent.parent
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor/arm64/vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
commands=[]
results=[]

def run(w,label,args,required=True):
    args=list(map(str,args))
    p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=60)
    (w/(label+'.out')).write_text(p.stdout)
    (w/(label+'.err')).write_text(p.stderr)
    commands.append(dict(cwd=str(w),argv=args,exit=p.returncode))
    if required and p.returncode:raise SystemExit('FAIL '+label+': '+(p.stdout+p.stderr)[-1500:])
    return p

def result(q,label,p,ok,checks=1):
    results.append(dict(case=f'Q{q}-'+label,passed=checks if ok else 0,failed=int(not ok),skipped=0,exit=p.returncode))
    detail=(p.stdout+p.stderr).splitlines()[-1] if p.stdout+p.stderr else 'exit '+str(p.returncode)
    print(('PASS ' if ok else 'FAIL ')+f'Q{q}-'+label+': '+detail,flush=True)

for q in (0,3):
    w=base/'build'/f'{"supported" if supported else "scalar"}-Q{q}';w.mkdir(exist_ok=True)
    for name in ['number-scan','scalar-support','fixed-integer','fixed-float']:
        shutil.copyfile(base/'src'/(name+'.as'),w/(name+'.as'))
        run(w,name+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fc','-Ffm','-Fao','-Fo',name+'.as'])
    shutil.copyfile(base/'src/scalars.as',w/'scalars.as')
    for name in (['float16-cases.as','integer-cases.as'] if supported else ['float-cases.as','float-kernel-cases.as','integer-cases.as']):
        shutil.copyfile(base/'build'/name,w/name)
    objects=['fixed-integer.o','fixed-float.o','scalar-support.o','number-scan.o']
    for stem in (['integer-test','float16-test','scan-errors'] if supported else ['integer-test','float-test','scan-errors','float-kernel']):
        shutil.copyfile(base/'test'/(stem+'.as'),w/(stem+'.as'))
        if stem=='float16-test':shutil.copyfile(base/'test/float-test.as',w/'float-test.as')
        run(w,stem+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fc','-Ffm','-Fao','-Fx='+stem,stem+'.as',*objects])
    for stem in (['integer-test','float16-test'] if supported else ['integer-test','float-test']):
        p=run(w,stem+'-check',['env','LIBDEV_BUILD='+str(w),'SCALAR_ONLY='+stem,'SCALAR_SUPPORTED='+('1' if supported else ''),'python3',base/'test/scalar-check.py'],False)
        counts=json.loads((w/(stem+'-results.json')).read_text()) if not p.returncode else {}
        count=counts.get('integers',counts.get('floats',0))+counts.get('streams',0)
        result(q,stem,p,p.returncode==0 and not p.stderr,count)
    p=run(w,'scalar-errors',['env','LIBDEV_BUILD='+str(w),'SCALAR_SUPPORTED='+('1' if supported else ''),'python3',base/'test/scalar-errors.py'],False)
    m=re.fullmatch(r'Scalar errors: PASS (\d+); FAIL 0; SKIP 0\n',p.stdout)
    result(q,'scalar-errors',p,p.returncode==0 and not p.stderr and bool(m),int(m[1]) if m else 0)
    if not supported:
        p=run(w,'float-kernel',[w/'float-kernel'],False)
        m=re.search(r'PASS float kernel: (\d+); ROUNDING 45\n$',p.stdout)
        deltas=[]
        for line in p.stdout.splitlines():
            if line.startswith('ROUNDING128 '):
                lo,hi,elo,ehi=map(int,line.split()[1:])
                deltas.append(abs((((hi%2**64)<<64)|(lo%2**64))-(((ehi%2**64)<<64)|(elo%2**64))))
        ok=p.returncode==0 and not p.stderr and bool(m) and len(deltas)==45 and max(deltas)==1
        result(q,'float-kernel',p,ok,int(m[1]) if m else 0)
    if supported:
        for stem in ['integer-test','float16-test']:
            run(w,stem+'-noinline-compile',[root/'bin/aldor','-laxllib',f'-Q{q}','-Qno-inline','-Fc','-Ffm','-Fao','-Fx='+stem+'-noinline',stem+'.as',*objects])
            shutil.copyfile(w/(stem+'-noinline'),w/stem)
            p=run(w,stem+'-noinline-check',['env','LIBDEV_BUILD='+str(w),'SCALAR_ONLY='+stem,'SCALAR_SUPPORTED=1','python3',base/'test/scalar-check.py'],False)
            counts=json.loads((w/(stem+'-results.json')).read_text()) if not p.returncode else {}
            count=counts.get('integers',counts.get('floats',0))+counts.get('streams',0)
            result(q,stem+'-noinline',p,p.returncode==0 and not p.stderr,count)
    shutil.copyfile(base/'test/scalar-code.as',w/'scalar-code.as')
    for policy,flags in [('inline',[]),('boundary',['-Qno-inline'])]:
        run(w,'scalar-'+policy+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',*flags,'-Fc','-Ffm','-Fao','scalar-code.as'])
        code=(w/'scalar-code.c').read_text()
        init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1]
        glob=re.search(r'extern FiClos (G_\w+);',code)[1]
        driver=(base/'test/scalar-driver.c').read_text().replace('INIT__0_scalar_MINUS_code()',init+'()')
        driver=driver.replace('SCALAR_INITIALIZE','((void(*)(FiEnv))'+glob+'->prog->fun)('+glob+'->env)')
        (w/'driver.c').write_text(driver)
        run(w,'scalar-'+policy+'-link',['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include'),'driver.c',*objects,
                                     '-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','scalar-'+policy])
        for mode,count in ([('integers',18),('float16',4)] if supported else [('integers',18),('float16',4),('float32',1),('float64',1),('nan',1)]):
            p=run(w,policy+'-'+mode,[w/('scalar-'+policy),mode],False)
            expected=f'PASS scalar boundary {mode}: {count} check'+('s' if count!=1 else '')+'\n'
            result(q,policy+'-'+mode,p,p.returncode==0 and not p.stderr and p.stdout==expected,count)
        run(w,'scalar-'+policy+'-assembly',['/usr/bin/clang','-std=c99','-O3','-S','-I'+str(root/'include'),'driver.c','-o','scalar-'+policy+'.s'])
        for ext in ['c','fm']:
            shutil.copyfile(w/('scalar-code.'+ext),w/('scalar-'+policy+'.'+ext))
    run(w,'integer-assembly',['/usr/bin/clang','-std=c99','-O3','-S','-I'+str(root/'include'),'fixed-integer.c','-o','fixed-integer.s'])
totals={k:sum(r[k] for r in results) for k in ['passed','failed','skipped']}
(base/'build'/('supported-matrix.json' if supported else 'scalar-matrix.json')).write_text(json.dumps(dict(results=results,totals=totals,commands=commands),indent=2)+'\n')
print(('Supported scalar matrix:' if supported else 'Scalar matrix:'),totals)
raise SystemExit(bool(totals['failed']))

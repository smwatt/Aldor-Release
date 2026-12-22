"""Focused Q0/Q3 intended-convention reproductions; unresolved cases FAIL.

Artifacts include exact commands, FOAM, C and assembly. Each fixture has its
own directory. Native C is linked locally against the stable installation.
"""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
base = Path(__file__).resolve().parent.parent
out = base/'build/referral'
out.mkdir(parents=True,exist_ok=True)
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor/arm64/vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
results=[]
commands=[]

def run(w,label,args):
    args=list(map(str,args))
    try:
        p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=25)
    except subprocess.TimeoutExpired as e:
        p=subprocess.CompletedProcess(args,124,e.stdout or b'',e.stderr or b'')
        p.stdout=p.stdout.decode() if isinstance(p.stdout,bytes) else p.stdout
        p.stderr=p.stderr.decode() if isinstance(p.stderr,bytes) else p.stderr
        p.stderr+='\nTIMEOUT 25s'
    (w/(label+'.out')).write_text(p.stdout)
    (w/(label+'.err')).write_text(p.stderr)
    commands.append(dict(cwd=str(w),argv=args,exit=p.returncode))
    return p

def compile(w,stem,q):
    return run(w,stem+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',
                               '-Qno-inline','-Fao','-Fc','-Ffm',stem+'.as'])

expected={
 'wide-control':'PASS wide control: minimum is nonzero\n',
 'packed-use':'PASS packed separate: 3 checks\n',
 'packed-dom':'PASS packed domain: both words preserved\n',
 'packed-multi':'PASS packed multiple results\n',
 'packed-nest':'PASS nested packed expression\n',
 'packed-lit':'PASS packed literal recognized\n',
 'packed-fplit':'PASS packed floating literal\n',
 'packed-fcall':'PASS packed floating method result\n',
 'wide-export':'PASS wide export: minimum is nonzero\n',
 'packed-cast':'PASS packed coercion syntax\n',
}
for q in (0,3):
    for stem,want in expected.items():
        w=out/(f'Q{q}-'+stem);w.mkdir(exist_ok=True)
        for src in (base/'build').glob('*.ao'):
            shutil.copyfile(src,w/src.name)
        shutil.copyfile(base/'src/scalars.as',w/'scalars.as')
        shutil.copyfile(base/'test'/(stem+'.as'),w/(stem+'.as'))
        extra=[]
        p=None
        if stem=='packed-use':
            shutil.copyfile(base/'test/packed-prod.as',w/'packed-prod.as')
            p=compile(w,'packed-prod',q)
            extra=['packed-prod.c']
        if p is None or p.returncode==0:
            p=compile(w,stem,q)
        phase='compile'
        if not p.returncode:
            code=(w/(stem+'.c')).read_text()
            init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1]
            glob=re.search(r'extern FiClos (G_\w+);',code)[1]
            (w/'driver.c').write_text('#include "'+stem+'.c"\nint main(void){fiInitialiseFpu();'+init+'();'
                '((void(*)(FiEnv))'+glob+'->prog->fun)('+glob+'->env);return 0;}\n')
            objects=[base/'build'/n for n in ['scalar-support.o','fixed-integer.o','fixed-float.o','number-scan.o']]
            p=run(w,'link',['/usr/bin/clang','-std=c99','-O2','-I'+str(root/'include'),
                           'driver.c',*extra,*objects,'-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','run'])
            phase='link'
            if not p.returncode:
                run(w,'assembly',['/usr/bin/clang','-std=c99','-O3','-S','-I'+str(root/'include'),'driver.c','-o','driver.s'])
                p=run(w,'execute',[w/'run']);phase='execute'
        ok=p.returncode==0 and p.stdout==want and not p.stderr
        results.append(dict(case=f'Q{q}-'+stem,passed=int(ok),failed=int(not ok),skipped=0,
                            phase=phase,exit=p.returncode,detail=(p.stdout+p.stderr).strip() or f'{phase}: exit {p.returncode}'))
        print(('PASS ' if ok else 'FAIL ')+results[-1]['case']+': '+results[-1]['detail'][-500:],flush=True)
totals={k:sum(r[k] for r in results) for k in ['passed','failed','skipped']}
(base/'build/compiler-referral.json').write_text(json.dumps(dict(installation=str(root.resolve()),results=results,totals=totals,commands=commands),indent=2)+'\n')
print('Compiler referral:',totals)
raise SystemExit(bool(totals['failed']))

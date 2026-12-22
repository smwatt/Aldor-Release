"""Focused local storage checks, including real separately compiled boundaries."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess

base=Path(__file__).resolve().parent.parent
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
commands=[]
passed=0
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span']
objects=[s+'.o' for s in providers]+['access-kernel.o']
errors=['array-capacity','array-bytes']+[p+'-'+s for p in ['ro','rw'] for s in
        ['reversed','limit','empty-outside','sub-left','sub-right','sub-reversed','sub-empty-outside','high']]
type_errors={
    'digit-as-index':'f(i:Index):Index==i; x:Index:=f(0@Digit);',
    'index-as-digit':'f(d:Digit):Digit==d; x:Digit:=f(0@Index);',
    'digit-coerce-index':'x:Index:=(0@Digit)::Index;',
    'index-coerce-digit':'x:Digit:=(0@Index)::Digit;',
    'digit-assignment':'x:Index:=0@Digit;',
    'index-plus-digit':'x:Index:=0@Index + 1@Digit;',
    'readonly-write':'a:NewArray(Digit):=new(1@Nat); s:DigitSpan:=span(a); set!(s,0@Index,1@Digit);',
    'readonly-to-writable':'a:NewArray(Digit):=new(1@Nat); s:DigitSpan:=span(a); w:DigitSpanRW:=s::DigitSpanRW;',
}

def run(w,label,args,required=True):
    args=list(map(str,args))
    p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=60)
    (w/(label+'.out')).write_text(p.stdout)
    (w/(label+'.err')).write_text(p.stderr)
    commands.append(dict(cwd=str(w),argv=args,exit=p.returncode))
    if required and p.returncode:
        raise RuntimeError(label+': '+(p.stdout+p.stderr)[-3000:])
    return p

def require(ok,label,count=1):
    global passed
    if not ok: raise RuntimeError('FAIL '+label)
    passed+=count

def compile_as(w,stem,q,extra=(),link=False):
    flags=['-laxllib',f'-Q{q}',*extra,'-Fao','-Fc','-Ffm']
    flags+=['-Fx='+stem,*[stem+'.as'],*objects] if link else ['-Fo',stem+'.as']
    return run(w,stem+'-compile',[root/'bin/aldor',*flags])

for q in (0,3):
    w=base/'build'/f'storage-Q{q}'; w.mkdir(exist_ok=True)
    shutil.copyfile(base/'src/span-rep.as',w/'span-rep.as')
    for stem in providers:
        shutil.copyfile(base/'src'/(stem+'.as'),w/(stem+'.as'))
        compile_as(w,stem,q)
    shutil.copyfile(base/'src/storage.as',w/'storage.as')
    shutil.copyfile(base/'src/span-rep.as',w/'span-rep.as')
    shutil.copyfile(base/'test/access-kernel.as',w/'access-kernel.as')
    compile_as(w,'access-kernel',q)
    for policy,flags in [('normal',[]),('boundary',['-Qno-inline'])]:
        shutil.copyfile(base/'test/storage-test.as',w/'storage-test.as')
        compile_as(w,'storage-test',q,flags,True)
        p=run(w,'storage-'+policy,[w/'storage-test'])
        m=re.fullmatch(r'PASS storage: (\d+); FAIL 0; SKIP 0\n',p.stdout)
        require(bool(m) and not p.stderr,f'Q{q} {policy}',int(m[1]) if m else 0)
        print(f'PASS Q{q} storage {policy}: {m[1]}',flush=True)
    shutil.copyfile(base/'test/storage-errors.as',w/'storage-errors.as')
    compile_as(w,'storage-errors',q,link=True)
    for case in errors:
        p=run(w,'error-'+case,[w/'storage-errors',case],False)
        expected='NewArray: capacity too large' if case.startswith('array') else ('subspan: invalid bounds' if 'sub-' in case else 'span: invalid bounds')
        log=p.stdout+p.stderr
        require(expected+'\n' in log and 'UNEXPECTED SUCCESS' not in log,'Q'+str(q)+' '+case)
    prefix='#include "axllib"\n#include "storage.as"\nimport from Index,Digit,Nat,NewArray(Digit),DigitSpan,DigitSpanRW;\n'
    for case,body in type_errors.items():
        (w/'type-error.as').write_text(prefix+body+'\n')
        p=run(w,'type-'+case,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','type-error.as'],False)
        require(p.returncode!=0 and '(Error)' in p.stdout+p.stderr and '(Fatal Error)' not in p.stdout+p.stderr,'Q'+str(q)+' '+case)
    print(f'PASS Q{q} storage errors: {len(errors)} runtime, {len(type_errors)} type',flush=True)
    # Generated code plus independently written C calls use ordinary Word ABI.
    shutil.copyfile(base/'test/storage-code.as',w/'storage-code.as')
    compile_as(w,'storage-code',q)
    code=(w/'storage-code.c').read_text()
    init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1]
    glob=re.search(r'extern FiClos (G_\w+);',code)[1]
    driver=(base/'test/storage-driver.c').read_text().replace('STORAGE_INIT()',init+'()')
    driver=driver.replace('STORAGE_INITIALIZE','((void(*)(FiEnv))'+glob+'->prog->fun)('+glob+'->env)')
    (w/'driver.c').write_text(driver)
    cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')]
    instrument=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
    for stem in providers+['access-kernel']:
        run(w,stem+'-instrument',[*cc,*instrument,'-c',stem+'.c','-o',stem+'-count.o'])
    shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c')
    run(w,'count-compile',[*cc,'-c','storage-count.c','-o','storage-count.o'])
    run(w,'driver-link',[*cc,*instrument,'-DSTORAGE_OPTIMIZED='+str(q==3 and 1 or 0),'driver.c',
        *[s+'-count.o' for s in providers+['access-kernel']], 'storage-count.o',
        '-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','storage-driver'])
    p=run(w,'native-check',[w/'storage-driver'])
    m=re.fullmatch(r'PASS storage C: (\d+); FAIL 0; SKIP 0\nALLOC generated-code direct=(\d+) spans=(\d+) local-views=(\d+) \((\d+) calls\)\n',p.stdout)
    require(bool(m) and not p.stderr,f'Q{q} native calls',int(m[1]) if m else 0)
    print(f'PASS Q{q} native: {m[1]}; generated allocations direct/span/views {m[2]}/{m[3]}/{m[4]} ({m[5]} calls)',flush=True)
    run(w,'assembly',[*cc,'-DSTORAGE_OPTIMIZED='+str(q==3 and 1 or 0),'-S','driver.c','-o','storage-code.s'])
    if q==3:
        # Check whole bodies, not only a hand-picked line from each loop.
        quality={}
        for name in ['Index','Difference','Digit','Length','Get','Put','ReadOnly','ArrayKernel','SpanKernel','ViewKernel']:
            body=re.search(r'\nCF\d+_storage'+name+r'\([^;]*?\n\{(.*?)\n\}',code,re.S)[1]
            normal=body.split('L3:\tfiFputs')[0] if name=='ViewKernel' else body
            require(not re.search(r'fi(?:Call|CCall|Clos|0RecNew|0New|NARYNew|Box)',normal),'Q3 native '+name)
            quality[name]=dict(allocation=False,dispatch=False,body=body)
        (w/'quality.json').write_text(json.dumps(quality,indent=2)+'\n')

(base/'build/storage-results.json').write_text(json.dumps(dict(passed=passed,failed=0,skipped=0,commands=commands),indent=2)+'\n')
print(f'Storage suite: PASS {passed}; FAIL 0; SKIP 0')

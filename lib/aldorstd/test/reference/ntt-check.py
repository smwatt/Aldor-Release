"""Generic product gate plus independent DFT, inverse and guard checks."""
from pathlib import Path
import json, os, random, re, shutil, subprocess, sys
from field_parameters import ntt_fields

base=Path(__file__).resolve().parent.parent
fieldIndex=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--field=')),2))
method=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--method=')),2))
field=ntt_fields()[fieldIndex]
kind='ntt'+(f'-f{fieldIndex}-m{method}' if any(a.startswith(('--field=','--method=')) for a in sys.argv) else '')
tag=next((a.split('=',1)[1]for a in sys.argv if a.startswith('--tag=')),'')
if tag:kind+='-'+tag
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
if '--reuse' not in sys.argv:
    p=subprocess.run([sys.executable,base/'test/karatsuba-check.py','--ntt',*[a for a in sys.argv[1:] if a!='--reuse']],env=env)
    if p.returncode:raise SystemExit(p.returncode)
commands=[];results=[];rng=random.Random(170066);G=0xfedcba9876543210
for level in ([3,0] if '--all' in sys.argv else [3]):
    w=base/'build'/f'{kind}-Q{level}'
    providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span',
               'digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core',
               'karatsuba','modular','ntt-field','ntt']
    def run(label,args,**kw):
        args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw)
        commands.append(dict(argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
        if p.returncode or p.stderr:raise RuntimeError(label+': '+(p.stdout+p.stderr)[-1500:])
        return p
    code=(w/'karatsuba-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
    driver=(base/'test/ntt-transform.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)')
    (w/'transform-driver.c').write_text(driver)
    cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
    run('transform-link',[*cc,*inst,'transform-driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','transform-check'])
    p=field['p'];g=field['g'];q=field['q'];cases=[]
    for lg in range(0,10 if level==3 else 6):
        n=1<<lg;omega=pow(g,1<<(q-lg),p)
        for organization in [1,2]:
            for pattern in range(3):
                v=[rng.randrange(p) for _ in range(n)] if pattern==0 else [p-1]*n if pattern==1 else [int(i==n-1) for i in range(n)]
                # Direct O(n^2) DFT is independent of the butterfly implementation.
                if n<=16:
                    expected=[sum(v[j]*pow(omega,j*k,p) for j in range(n))%p for k in range(n)]
                else:
                    # Independent recursive even/odd definition, not either loop order.
                    def dft(a,root):
                        if len(a)==1:return a
                        even=dft(a[::2],root*root%p);odd=dft(a[1::2],root*root%p);h=len(a)//2;r=[0]*len(a);w0=1
                        for i in range(h):
                            t=w0*odd[i]%p;r[i]=(even[i]+t)%p;r[i+h]=(even[i]-t)%p;w0=w0*root%p
                        return r
                    expected=dft(v,omega)
                cases.append((n,0,organization,v,expected))
                cases.append((n,1,organization,expected,v))
    data=str(len(cases))+'\n'+''.join(' '.join(map(str,[n,inv,org,*v]))+'\n' for n,inv,org,v,e in cases)
    (w/'transform-cases.txt').write_text(data)
    out=run('transform-oracle',[w/'transform-check'],input=data).stdout.splitlines();assert len(out)==len(cases),(len(out),len(cases))
    checks=0
    for i,(line,c) in enumerate(zip(out,cases)):
        objects,nbytes,*got=map(int,line.split());n,inv,org,v,e=c
        assert got==[G]*3+e+[G]*5,(i,c[:3],got,e)
        if level==3:assert objects==0 and nbytes==0,(i,objects,nbytes)
        checks+=len(got)
    results.append(dict(q=level,contracts=len(cases),checks=checks));print('PASS transforms',kind,results[-1],flush=True)
    run('assembly',['/usr/bin/otool','-tvV','check'])
(base/'build'/(kind+'-transform-results.json')).write_text(json.dumps(dict(field=field,method=method,results=results,commands=commands),indent=2)+'\n')

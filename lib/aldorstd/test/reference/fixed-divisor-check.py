"""Fixed-divisor reciprocal proof model, arithmetic oracle and matched batch test."""
from pathlib import Path
import json,os,random,re,statistics,subprocess,sys
base=Path(__file__).resolve().parent.parent;w=base/'build/radix-Q3';root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
# Require matching compiler-verified providers/client from the focused radix gate.
for name in ['radix-parameters','radix-conversion']:
 assert (w/(name+'.as')).read_bytes()==(base/'src'/(name+'.as')).read_bytes(),('run radix-check.py first',name)
assert (w/'radix-code.as').read_bytes()==(base/'test/radix-code.as').read_bytes(),'run radix-check.py first'
commands=[]
def run(label,args,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw);commands.append(dict(argv=args,exit=p.returncode));(w/('fixed-'+label+'.out')).write_text(p.stdout);(w/('fixed-'+label+'.err')).write_text(p.stderr)
 assert p.returncode==0 and not p.stderr,(label,p.returncode,(p.stdout+p.stderr)[-2000:]);return p
code=(w/'radix-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
(w/'fixed-driver.c').write_text((base/'test/fixed-divisor-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)'))
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','radix-parameters','radix-conversion']
cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
run('link',[*cc,*inst,'fixed-driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','fixed-check'])
rng=random.Random(18006419);B=1<<64;mask=B-1;G=0xfedcba9876543210
# Independently verify the reciprocal accuracy/correction bound for several widths.
models=0;fixes=0
for width in [8,16,32,64]:
 beta=1<<width
 for _ in range(6000):
  d=rng.randrange(2,beta);r=rng.randrange(d);low=rng.randrange(beta);n=r*beta+low;z=beta*beta//d;q0=n*z//(beta*beta);q,rem=divmod(n,d)
  assert q0 in [q-1,q] and 0<=n-q0*d<2*d and 0<=rem<d;models+=1;fixes+=q0!=q
cases=[]
for d in [1,2,3,4,7,10**19,1<<32,(1<<63)-1,1<<63,(1<<63)+1,B-2,B-1]+[rng.randrange(2,B) for _ in range(80)]:
 for n in [0,1,2,4,8,32,65]:
  rin=rng.randrange(d);a=[rng.getrandbits(64) for _ in range(n)];cases.append((n,d,rin,a))
for d in [1,2,3,10**19,(1<<63)-1,1<<63,(1<<63)+1,B-1]:
 for n in [1,2,8]:
  for rin in sorted({0,d-1}):
   for digit in [0,mask]:cases.append((n,d,rin,[digit]*n))
def data(cs):return str(len(cs))+'\n'+''.join(' '.join(map(str,[n,d,r,*a]))+'\n' for n,d,r,a in cs)
def verify(out,cs):
 rows=[]
 for line in out.stdout.splitlines():
  ci,fast,sample,it,ns,ac,ab,rb,rem,*got=map(int,line.split());n,d,rin,a=cs[ci];x=rin*(B**n)+sum(v<<(64*j) for j,v in enumerate(a));q,r=divmod(x,d);expected=[(q>>(64*j))&mask for j in range(n)]+[G]*8
  assert rem==r and got==expected,(ci,fast,rem,r,got,expected);assert ac==ab==rb==0,(ci,fast,ac,ab,rb);rows.append(dict(case=ci,fast=fast,sample=sample,ns=ns/it,n=n,d=d))
 return rows
rows=verify(run('oracle',[w/'fixed-check'],input=data(cases)),cases)
benchCases=[(n,d,0,[rng.getrandbits(64) for _ in range(n)]) for n in [1,2,4,8,16,32,128,512] for d in [10**19,3,B-1]]
br=verify(run('bench',[w/'fixed-check','bench'],input=data(benchCases)),benchCases);summary=[]
for ci,(n,d,_,_) in enumerate(benchCases):
 vals=[[r['ns'] for r in br if r['case']==ci and r['fast']==fast] for fast in [0,1]]
 summary.append(dict(n=n,d=d,ordinary_ns=statistics.median(vals[0]),reciprocal_ns=statistics.median(vals[1]),ordinary_range=[min(vals[0]),max(vals[0])],reciprocal_range=[min(vals[1]),max(vals[1])]))
 print(n,d,round(summary[-1]['ordinary_ns'],2),round(summary[-1]['reciprocal_ns'],2),flush=True)
(base/'build/L1.8-fixed-divisor-results.json').write_text(json.dumps(dict(modelCases=models,modelCorrections=fixes,cases=len(cases),measurements=summary,commands=commands),indent=2)+'\n');print('PASS fixed-divisor',len(cases),'cases, zero allocation;',models,'independent precision models')
run('assembly',['/usr/bin/otool','-tvV','fixed-check'])

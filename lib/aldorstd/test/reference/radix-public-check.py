"""Independently compiled public radix interfaces and exact error/allocation tests."""
from pathlib import Path
import json,os,random,re,subprocess,sys
base=Path(__file__).resolve().parent.parent;w=base/'build';root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core','classical-division','modular','ntt-field','ntt','hybrid-multiplication','recip-core','reciprocal-division','radix-parameters','radix-conversion','recursive-radix','hybrid-division','integer-core','integer-functions','new-integer']
commands=[]
def run(label,args,required=True,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw);commands.append(dict(argv=args,exit=p.returncode));(w/('L1.8-public-'+label+'.out')).write_text(p.stdout);(w/('L1.8-public-'+label+'.err')).write_text(p.stderr)
 if required and (p.returncode or p.stderr):raise RuntimeError(label+': '+(p.stdout+p.stderr)[-3000:])
 return p
(w/'radix-public-code.as').write_text((base/'test/radix-public-code.as').read_text());run('compile',[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm','radix-public-code.as'])
code=(w/'radix-public-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
(w/'L1.8-public-driver.c').write_text((base/'test/radix-public-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)'))
cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
for s in providers:run(s+'-c',[*cc,*inst,'-c',s+'.c','-o','L1.8-public-'+s+'.o'])
run('count',[*cc,'-c',base/'test/storage-count.c','-o','L1.8-public-count.o'])
run('link',[*cc,*inst,'L1.8-public-driver.c',*['L1.8-public-'+s+'.o' for s in providers],'L1.8-public-count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','L1.8-public-check'])
B=1<<64;rng=random.Random(180018);cases=[];answers=[]
radices={0,*range(2,37),255,256,257,65536,1<<32,(1<<63)+1,B-1,10**19}
for b in range(2,37):
 d=1
 while d*b<=B:d*=b
 radices.add(d%B)
for radix in sorted(radices):
 d=radix or B
 for x in [0,1,-1,d-1,d,d+1,-(d*d+1),rng.getrandbits(1300),rng.getrandbits(513)]:
  for n in [0,1]:
   if n and x<0:continue
   sx=str(x);cases.append(f'0 {n} {radix} {len(sx)} {sx}')
   v=abs(x);digits=[]
   while v:v,a=divmod(v,d);digits.append(a)
   answers.append(' '.join(map(str,[len(digits) or 1,*(digits or [0])])))
  v=abs(x);digits=[]
  while v:v,a=divmod(v,d);digits.append(a)
  digits.extend([0,0])
  for n in [0,1]:cases.append(' '.join(map(str,[1,n,radix,len(digits),*digits])));answers.append(str(abs(x)))
out=run('oracle',[w/'L1.8-public-check'],input=str(len(cases))+'\n'+'\n'.join(cases)+'\n');assert out.stdout.splitlines()==answers, next(((i,a,b) for i,(a,b) in enumerate(zip(out.stdout.splitlines(),answers)) if a!=b),out.stdout[-1000:])
errors=[]
for nat in [0,1]:
 for kind in [0,1]:errors.append(([kind,nat,1],'Invalid radix base'))
 for d in [2,3,10**19,(1<<63)+1,B-1]:errors.append(([1,nat,d,d],'Invalid radix digit'))
for i,(args,msg) in enumerate(errors):
 p0=run('error-'+str(i),[w/'L1.8-public-check',*args],required=False)
 assert p0.returncode==0 and p0.stdout.splitlines()==[msg] and p0.stderr=='result-array-allocations 0\n',(args,p0.stdout,p0.stderr)
(w/'L1.8-public-radix-results.json').write_text(json.dumps(dict(cases=len(cases),negativeTests=len(errors),commands=commands),indent=2)+'\n');print('PASS public radix',len(cases),'value/representation cases;',len(errors),'exact diagnostics, all before result allocation')

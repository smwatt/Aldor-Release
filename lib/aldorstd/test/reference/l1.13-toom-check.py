"""Independent Toom interpolation/guard oracle; allocation failure is explicit."""
from pathlib import Path
import argparse,json,os,random,re,shutil,subprocess

base=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('cohort');p.add_argument('--q',type=int,default=3);p.add_argument('--allow-allocations',action='store_true');a=p.parse_args()
cohort=base/'build/L1.13'/a.cohort;identity=json.loads((cohort/'identity.json').read_text());root=Path(identity['root'])
w=base/'build/L1.13'/('toom-check-'+a.cohort+'-Q'+str(a.q));w.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,ALDORROOT=str(root),TMPDIR=str(base/'build/L1.13-compiler/tmp'),PYTHONDONTWRITEBYTECODE='1')
commands=[]
def run(label,args,**kw):
 r=subprocess.run(list(map(str,args)),cwd=w,env=env,capture_output=True,text=True,timeout=180,**kw)
 commands.append(dict(argv=list(map(str,args)),exit=r.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
 assert r.returncode==0,(label,(r.stdout+r.stderr)[-3000:]);return r
for f in cohort.iterdir():
 if f.suffix in ['.ao','.as','.o']and f.name not in ['client.o','l1.13-client.ao','l1.13-client.as']:shutil.copyfile(f,w/f.name)
shutil.copyfile(base/'bench/l1.13-toom.as',w/'l1.13-toom.as')
run('toom',[root/'bin/aldor','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm','l1.13-toom.as'])
client=(base/'test/karatsuba-code.as').read_text().replace('#library Algorithms','#library T3 "l1.13-toom.ao"\nimport from T3;\n#library Algorithms',1)
client=client.replace('MultiplyTest(KaratsubaMultiplication(c))','MultiplyTest(Toom3Multiplication(Toom3Multiplication(Toom3Multiplication(KaratsubaMultiplication(40@SingleInteger pretend SNat),c),c),c))')
client=client.replace('import from SNat,SInt,Index','import from SingleInteger;\nimport from SNat,SInt,Index',1)
(w/'karatsuba-code.as').write_text(client);run('client',[root/'bin/aldor','-laxllib','-Q'+str(a.q),'-Fao','-Fc','-Ffm','karatsuba-code.as'])
c=(w/'karatsuba-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1]
driver=(base/'test/karatsuba-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){g}->prog->fun)({g}->env)')
(w/'driver.c').write_text(driver)
flags=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];hooks=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
run('toom-c',[*flags,*hooks,'-c','l1.13-toom.c','-o','l1.13-toom.o'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','l1.13-toom']
run('link',[*flags,*hooks,'driver.c',*[s+'.o'for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
rng=random.Random(131330);mask=(1<<64)-1;guard=0xfedcba9876543210;cases=[]
shapes=[(0,0),(0,9),(1,1),(2,3),(3,3),(4,5),(7,8),(8,9),(11,17),(16,16),(31,32),(40,41),(63,64),(95,97),(127,128),(128,129),(129,257),(257,257),(383,511),(512,513),(1024,1024)]
for nx,ny in shapes:
 for cutoff in [4,16,128]:
  for pattern in range(4):
   x=[rng.getrandbits(64)for _ in range(nx+6)];y=[rng.getrandbits(64)for _ in range(ny+8)]
   if pattern==1:x[2:2+nx]=[mask]*nx;y[3:3+ny]=[mask]*ny
   if pattern==2:x[2:2+nx]=[1]*(nx//2)+[0]*(nx-nx//2);y[3:3+ny]=[0]*(ny//2)+[mask]*(ny-ny//2)
   if pattern==3:x[2:2+nx]=[rng.choice([0,1,mask])for _ in range(nx)];y[3:3+ny]=[rng.choice([0,1,mask])for _ in range(ny)]
   for accumulating in [0,1]:
    pad=pattern%3;nr=nx+ny+pad
    v=sum(d<<(64*i)for i,d in enumerate(x[2:2+nx]))*sum(d<<(64*i)for i,d in enumerate(y[3:3+ny]))
    if accumulating:v+=sum(guard<<(64*i)for i in range(nr))
    carry,v=divmod(v,1<<(64*nr))
    expected=[carry]+x+y+[guard]*4+[(v>>(64*i))&mask for i in range(nr)]+[guard]*6+[guard]*12
    cases.append((nx,ny,pad,cutoff,accumulating,x,y,expected))
data=str(len(cases))+'\n'+''.join(' '.join(map(str,[nx,ny,pad,cut,aug]+x+y))+'\n'for nx,ny,pad,cut,aug,x,y,e in cases)
(w/'cases.txt').write_text(data);r=run('oracle',[w/'check'],input=data);assert not r.stderr
lines=r.stdout.splitlines();assert len(lines)==len(cases),(len(lines),len(cases),r.stdout[-1000:])
maximum=0;objects=0;checks=0
for i,(line,case)in enumerate(zip(lines,cases)):
 nw,ac,bytes_,qc,qb,*got=map(int,line.split());assert got==case[-1],(i,case[:5],got[:10],case[-1][:10])
 if a.q==3:assert qc==qb==0
 maximum=max(maximum,bytes_);objects=max(objects,ac);checks+=len(got)
result=dict(cohort=a.cohort,q=a.q,contracts=len(cases),checks=checks,maxBytes=maximum,maxObjects=objects,
 zeroAllocationGate=maximum==objects==0,diagnosticOnly=a.allow_allocations,
 providerDependencyOptimization=identity['q'],ToomProviderOptimization=a.q)
(w/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS Toom mathematical/guard oracle',result,flush=True)
run('assembly',['/usr/bin/otool','-tvV','check'])
if a.q==3 and not a.allow_allocations:assert maximum==objects==0,'Toom remains allocation-unqualified; retained mathematical results are separate'

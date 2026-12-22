"""Deterministic Python-integer oracle, preservation and allocation checks."""
from pathlib import Path
import copy,json,os,random,re,shutil,subprocess,sys
base=Path(__file__).resolve().parent.parent
source=next((Path(a.split('=',1)[1]).resolve()for a in sys.argv if a.startswith('--source=')),base/'src')
tag=next((a.split('=',1)[1]for a in sys.argv if a.startswith('--tag=')),'')
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
B=1<<64; M=B-1
rng=random.Random(140064)
cases=[]
def value(v):return sum(x<<(64*i) for i,x in enumerate(v))
def add(op,nr=0,nx=0,ny=0,*,rv=None,xv=None,yv=None,d=0,c=0,k=1,pos=0,alias=0,overlap=False):
 rs,xs,ys=3,5,7
 xi,yi=1,2
 if alias in (1,3):xi=0;xs=rs;nx=nr
 if alias in (2,3):yi=0;ys=rs;ny=nr
 if overlap:yi=1;ys=xs+1
 arrays=[]
 for size in [rs+nr+3,max(xs+nx,ys+ny if yi==1 else 0)+3,ys+ny+3]:arrays.append([rng.getrandbits(64) for _ in range(size)])
 def put(a,start,n,v):arrays[a][start:start+n]=v if v is not None else [rng.getrandbits(64) for _ in range(n)]
 put(0,rs,nr,rv)
 if xi:put(xi,xs,nx,xv)
 if yi and not overlap:put(yi,ys,ny,yv)
 r=value(arrays[0][rs:rs+nr]);x=value(arrays[xi][xs:xs+nx]);y=value(arrays[yi][ys:ys+ny]);mod=B**nr
 result=copy.deepcopy(arrays);out=0;new=None
 if op==0:out=(x.bit_length()+63)//64
 elif op==1:out=x.bit_length()
 elif op==2:out=((x>y)-(x<y))&M
 elif op==3:out=(x>>(pos*k))&((1<<k)-1) if pos*k<x.bit_length()+64 else 0
 elif op in (4,22):out,new=divmod(x+y+c,mod)
 elif op==23:out,new=divmod(x+d,mod)
 elif op==24:new=(x-d)%mod;out=(new-(x-d))//mod
 elif op==5:new=(x-y-c)%mod;out=(new-(x-y-c))//mod
 elif op==6:out,new=divmod(r+x+c,mod)
 elif op==7:new=(r-x-c)%mod;out=(new-(r-x-c))//mod
 elif op==8:out,new=divmod(r+d,mod)
 elif op==9:new=(r-d)%mod;out=(new-(r-d))//mod
 elif op==10:out,new=divmod(r*d+c,mod)
 elif op==11:new,out=divmod(c*mod+r,d)
 elif op==12:out,new=divmod(x*d+c,mod)
 elif op in (13,19):out,new=divmod(r+x*d+c,mod)
 elif op==14:new=(r-x*d-c)%mod;out=(new-(r-x*d-c))//mod
 elif op==15:out,new=divmod((r<<k)+c,mod)
 elif op==16:new,out=divmod(r+c*mod,1<<k)
 elif op in (17,20):new=x*y
 elif op in (18,21):out,new=divmod(r+x*y,mod)
 if new is not None:
  assert 0<=new<mod
  result[0][rs:rs+nr]=[(new>>(64*i))&M for i in range(nr)]
 assert 0<=out<=M
 # Direct reconstruction equations above use arbitrary-precision integers.
 cases.append(dict(op=op,meta=[op,rs,nr,xs,nx,ys,ny,xi,yi,d,c,k,pos],arrays=arrays,expected=[out]+sum(result,[])))

# Carefully selected empty, zero/max, high-zero and long-chain cases.
for n in [0,1,2,8,32]:
 for fill in [0,M]:
  for op in range(25):
   nx=n;ny=n;nr=n
   if op in (17,18,20,21):nr=2*n
   carry=M if op in (10,12,13,14,19) else (1 if op in (4,5,6,7,22) else 0)
   d=M
   if op==11:carry=M-1
   add(op,nr,nx,ny,rv=[fill]*nr,xv=[fill]*nx,yv=[fill]*ny,d=d,c=carry,k=1,pos=n)
 for op in [0,1,2,3]:add(op,0,n,n,xv=[1]+[0]*(n-1) if n else [],yv=[0]*n,k=63,pos=1)
 for op in [8,9]:
  add(op,n,rv=[M if op==8 else 0]*n,d=1)
 for op in [15,16]:
  for k in [0,1,63]:add(op,n,rv=[M]*n,c=(1<<k)-1,k=k)
 for op in [4,5,6,7,10,12,13,14,19,22]:
  add(op,n,n,n,d=M,c=1 if op in [4,5,6,7,22] else M,alias=1)
 for op in [4,5,22]:
  for alias in [2,3]:add(op,n,n,n,c=1,alias=alias)
# Extraction checks all widths and source word crossing, plus overflow-safe positions.
for width in range(1,65):
 for pos in [0,1,63//width,64//width,65//width,127//width,128//width,M]:
  add(3,0,3,0,k=width,pos=pos,xv=[M,0x8123456789abcdef,1])
# Seeded random contracts, variable and extra destination extents, unequal origins.
for op in range(25):
 for j in range(40):
  nx=rng.choice([0,1,2,3,7,17]);ny=rng.choice([0,1,2,5,11])
  nr=(nx+ny if op in [17,18,20,21] else max(nx,ny))+rng.randrange(4)
  d=rng.getrandbits(64);c=rng.getrandbits(64)
  k=rng.choice([0,1,2,17,32,63]);pos=rng.choice([0,1,2,4,63,M])
  if op==3:k=rng.randrange(1,65)
  if op in [4,5,6,7,22]:c&=1
  elif op in [11]:d=max(1,d);c%=d
  elif op in [15,16]:c&=(1<<k)-1
  add(op,nr,nx,ny,d=d,c=c,k=k,pos=pos,overlap=(j%7==0 and op in [2,4,5,17,18,20,21,22]))

# Larger balanced/unequal products, padded results and nonzero leading-zero values.
for nx,ny in [(4,128),(128,4),(64,64)]:
 for op in [17,18,20,21]:
  add(op,nx+ny+2,nx,ny,rv=[M]*(nx+ny+2))
for op in [4,5,12,13,14,17,18,20,21,22]:
 add(op,10,3,5,xv=[1,M,0],yv=[1,0,0,0,0],d=M,c=1)

# Explicit small-factor and divisor special paths, independent of random chance.
for n in [0,1,8]:
 for d in [0,1]:
  for c in [0,M]:
   for op in [10,12,13,14,19]:
    add(op,n,n,0,rv=[M]*n,xv=[M]*n,d=d,c=c)
 for op in [8,9]:add(op,n,rv=[M]*n,d=0)
 for d in [1,2,1<<63,M]:
  for c in sorted({0,d-1}):
   for fill in [0,M]:add(11,n,rv=[fill]*n,d=d,c=c)

# B50 normalized reciprocal division: normalization, cross-big-digit lookahead,
# maximum incoming remainder and both quotient corrections must preserve guards.
# Keep these in the normal digit gate, independently reconstructed above.
for d in [3,0x100000001,0x8000000000000001]:
 for n in [2,9]:
  for c in [0,d-1]:add(11,n,rv=[M if j%2 else 1 for j in range(n)],d=d,c=c)

# L1.12: the transported four-digit block must satisfy the FULL public row
# contract, not merely the zero-carry classical-leaf use. Include every tail,
# full-word carries, exact in-place use, incoming/local views and extra extent.
for n in [*range(12),15,16,17,31,32,33,63,64,65]:
 for d,c in [(0,M),(1,M),(M,0),(M,M),(0x8000000000000001,rng.getrandbits(64))]:
  for pad in [0,2]:
   for op in [13,19]:
    add(op,n+pad,n,rv=[M]*(n+pad),xv=[M if j%2==0 else 0 for j in range(n)],d=d,c=c)
  for op in [13,19]:add(op,n,n,rv=[M]*n,d=d,c=c,alias=1)

# ARITH1: full-word subtraction rows share the same ordinary public contract.
# Exercise both borrow-producing subtractions, every block tail, destination
# padding and exact in-place reads with an independent integer reconstruction.
for n in [*range(12),15,16,17,31,32,33,63,64,65]:
 for d,c in [(0,M),(1,M),(M,0),(M,M),(0x8000000000000001,rng.getrandbits(64))]:
  for pad in [0,2]:
   add(14,n+pad,n,rv=[0]*(n+pad),xv=[M if j%2==0 else 0 for j in range(n)],d=d,c=c)
  add(14,n,n,rv=[M]*n,d=d,c=c,alias=1)

# Full-digit set operations overwrite arbitrary destination contents, including
# zero/long carry chains, exact aliases and longer zero-extended destinations.
for n in [0,1,2,7,32]:
 for pad in [0,3]:
  for d in [0,1,M]:
   for op in [23,24]:
    for fill in [0,M]:add(op,n+pad,n,xv=[fill]*n,d=d)
 for op in [23,24]:add(op,n,n,rv=[M]*n,d=M,alias=1)

# Preserve exact commands and artifacts, isolate each compilation policy.
commands=[];totals=[]
def run(w,label,args,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=60,**kw)
 (w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 commands.append(dict(cwd=str(w),argv=args,exit=p.returncode))
 if p.returncode:raise RuntimeError(label+f' exit {p.returncode}, completed {len(p.stdout.splitlines())} lines: '+(p.stdout+p.stderr)[-1500:])
 return p
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication']
policies=[(3,False),(3,True),(0,True)] if '--all' in sys.argv else [(3,False)]
for q,boundary in policies:
 w=base/'build'/f'digits-{tag+"-" if tag else ""}Q{q}{"-boundary" if boundary else ""}'
 w.mkdir(exist_ok=True)
 for stem in providers:
  shutil.copyfile(source/(stem+'.as'),w/(stem+'.as'))
 shutil.copyfile(source/'storage.as',w/'storage.as')
 shutil.copyfile(source/'span-rep.as',w/'span-rep.as')
 for stem in providers:
  run(w,stem+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fo','-Fc','-Ffm',stem+'.as'])
 shutil.copyfile(base/'test/digit-code.as',w/'digit-code.as')
 flags=['-Qno-inline'] if boundary else []
 run(w,'digit-code-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',*flags,'-Fao','-Fc','-Ffm','digit-code.as'])
 code=(w/'digit-code.c').read_text()
 init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
 driver=(base/'test/digit-driver.c').read_text().replace('DIGIT_INIT()',init+'()').replace('DIGIT_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)')
 (w/'driver.c').write_text(driver)
 profile=dict(line.split('=',1)for line in (root/'.aldor-build-profile').read_text().splitlines()if'='in line)
 cc=[os.environ.get('HOST_CC',profile['cc']),'-std=c99','-O3','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(root/'include')]
 inst=['-Dfi0Alloc=storageAlloc','-Dfi0AllocScalar=storageScalarAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 for stem in providers:run(w,stem+'-native',[*cc,*inst,'-c',stem+'.c','-o',stem+'-count.o'])
 shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c')
 run(w,'counter-native',[*cc,'-c','storage-count.c','-o','storage-count.o'])
 run(w,'driver-native',[*cc,*inst,'driver.c',*[s+'-count.o' for s in providers],'storage-count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','digit-driver'])
 data=str(len(cases))+'\n'
 for case in cases:
  data+=' '.join(map(str,case['meta']))+'\n'
  for arr in case['arrays']:data+=' '.join(map(str,[len(arr)]+arr))+'\n'
 (w/'cases.txt').write_text(data)
 p=run(w,'oracle',[w/'digit-driver'],input=data)
 lines=p.stdout.splitlines()
 if p.stderr or len(lines)!=len(cases):raise RuntimeError('oracle incomplete: '+p.stdout[-1000:]+p.stderr)
 allocations={};runtime_bytes={};checks=0
 for ci,(line,case) in enumerate(zip(lines,cases)):
  got=list(map(int,line.split()));alloc=got.pop(1);allocated_bytes=got.pop(1)
  if got!=case['expected']:
   (w/'failure.json').write_text(json.dumps(dict(case=case,got=got),indent=2))
   raise RuntimeError(f'FAIL case {ci} op {case["op"]}; see {w}/failure.json')
  runtime_bytes[case['op']]=max(runtime_bytes.get(case['op'],0),allocated_bytes)
  checks+=len(got);allocations[case['op']]=max(allocations.get(case['op'],0),alloc)
 (w/'allocations.json').write_text(json.dumps(dict(generated=allocations,runtime_bytes=runtime_bytes),indent=2)+'\n')
 run(w,'assembly',[*cc,'-S','digit-code.c','-o','digit-code.s'])
 print(f'PASS digits Q{q}{" boundary" if boundary else ""}: {len(cases)} contracts; {checks} result/preservation checks; allocations {allocations}; bytes {runtime_bytes}',flush=True)
 if q==3 and any(v for op,v in runtime_bytes.items() if not boundary or op<19 or op in [23,24]):
  raise RuntimeError('kernel allocated: '+str(runtime_bytes))
 totals.append(dict(runtime_bytes=runtime_bytes,q=q,boundary=boundary,contracts=len(cases),checks=checks,allocations=allocations))
(base/('build/digit-results'+('-'+tag if tag else '')+'.json')).write_text(json.dumps(dict(results=totals,commands=commands),indent=2)+'\n')

print(f'Digit suite: PASS {sum(t["checks"] for t in totals)} result/preservation checks; {sum(t["contracts"] for t in totals)} contracts; FAIL 0; SKIP 0')

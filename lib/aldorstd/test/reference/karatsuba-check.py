"""Independent Python products; exact workspace, guards, GC and allocations."""
from pathlib import Path
import json,os,random,re,shutil,subprocess,sys
base=Path(__file__).resolve().parent.parent
source=next((Path(a.split('=',1)[1]).resolve()for a in sys.argv if a.startswith('--source=')),base/'src')
tag=next((a.split('=',1)[1]for a in sys.argv if a.startswith('--tag=')),'')
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba']
ntt='--ntt' in sys.argv
hybrid='--hybrid' in sys.argv
natural='--natural' in sys.argv
if ntt or hybrid:providers+=['modular','ntt-field','ntt']
if hybrid:providers+=['hybrid-multiplication']
kind='hybrid' if hybrid else 'ntt' if ntt else 'karatsuba'
if natural:kind='natural-karatsuba';providers+=['l1.13-natural-karatsuba']
fieldIndex=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--field=')),2))
method=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--method=')),2))
if ntt or hybrid:
 from field_parameters import ntt_fields,field_source,unsigned_constant
 field=ntt_fields()[fieldIndex]
 if any(a.startswith(('--field=','--method=')) for a in sys.argv):kind+=f'-f{fieldIndex}-m{method}'
rng=random.Random(150064);M=(1<<64)-1;G=0xfedcba9876543210;cases=[]
shapes=[(0,0),(0,5),(1,1),(2,2),(2,3),(3,3),(3,4),(4,7),(7,7),(8,9),(15,16),(17,17),(19,33),(32,65),(7,257),(64,64),(97,128),(129,257)]
if not(ntt or hybrid):shapes += [(39,39),(40,40),(41,41),(136,144)]
if hybrid:shapes += [(63,67),(64,65),(65,65),(127,129),(128,129),(129,129)]
for nx,ny in shapes:
 for c in [0,1,2,3,8,16,32,40]:
  for pattern in range(4):
   x=[rng.getrandbits(64) for _ in range(nx+6)];y=[rng.getrandbits(64) for _ in range(ny+8)]
   if pattern==1:x[2:2+nx]=[M]*nx;y[3:3+ny]=[M]*ny
   if pattern==2:x[2:2+nx]=[1]*(nx//2)+[0]*(nx-nx//2);y[3:3+ny]=[0]*(ny//2)+[M]*(ny-ny//2)
   if pattern==3:x[2:2+nx]=[rng.choice([0,1,M]) for _ in range(nx)];y[3:3+ny]=[rng.choice([0,1,M]) for _ in range(ny)]
   local=pattern%2;pad=0 if local else 3
   if pattern==3 and nx==ny:local+=2
   p=sum(v<<(64*i) for i,v in enumerate(x[2:2+nx]))*sum(v<<(64*i) for i,v in enumerate((x if local&2 else y)[3:3+ny]))
   carry=0
   if local&1:carry,p=divmod(p+sum(G<<(64*i) for i in range(nx+ny+pad)),1<<(64*(nx+ny+pad)))
   expected=[carry]+x+y+[G]*4+[(p>>(64*i))&M for i in range(nx+ny+pad)]+[G]*6+[G]*12
   cases.append((nx,ny,pad,c,local,x,y,expected))
for _ in range(120):
 nx=rng.randrange(1,90);ny=rng.randrange(1,180);c=rng.choice([1,3,7,16,32,40]);x=[rng.getrandbits(64) for _ in range(nx+6)];y=[rng.getrandbits(64) for _ in range(ny+8)]
 p=sum(v<<(64*i) for i,v in enumerate(x[2:2+nx]))*sum(v<<(64*i) for i,v in enumerate(y[3:3+ny]))
 cases.append((nx,ny,2,c,0,x,y,[0]+x+y+[G]*4+[(p>>(64*i))&M for i in range(nx+ny+2)]+[G]*6+[G]*12))
commands=[];results=[]
def run(w,label,args,required=True,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=120,**kw);commands.append(dict(cwd=str(w),argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 if required and p.returncode:raise RuntimeError(label+': '+(p.stdout+p.stderr)[-2000:])
 return p
allCases=[c for c in cases if c[3]==32] if ntt or hybrid else cases
for q in ([3,0] if '--all' in sys.argv else [3]):
 cases=allCases if q==3 or hybrid or '--extended' in sys.argv else [t for t in allCases if max(t[:2])<=33]
 w=base/'build'/f'{kind}{("-"+tag)if tag else""}-Q{q}';w.mkdir(exist_ok=True)
 for s in providers+['storage','span-rep']+(['ntt-kernel','modular-body','crt-residues'] if ntt or hybrid else []):shutil.copyfile((base/'bench'if s=='l1.13-natural-karatsuba'else source)/(s+'.as'),w/(s+'.as'))
 if ntt or hybrid:
  # Default acceptance must exercise the actual configured production field.
  # Only explicit representation/prime experiments replace that source.
  if any(a.startswith(('--field=','--method='))for a in sys.argv):
   (w/'ntt-field.as').write_text(field_source(field,method))
  p=w/'ntt.as';s=p.read_text().replace(unsigned_constant(7450580596923828125),unsigned_constant(field['g'])).replace(',59);',','+str(field['q'])+');');p.write_text(s)
 for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])
 client=(base/'test/karatsuba-code.as').read_text()
 if natural:
  client=client.replace('#library Algorithms','#library Natural "l1.13-natural-karatsuba.ao"\nimport from Natural;\n#library Algorithms',1).replace('MultiplyTest(KaratsubaMultiplication(c))','MultiplyTest(NaturalKaratsuba(c))')
 if hybrid:
  client=client.replace('#library Algorithms','#library H \"hybrid-multiplication.ao\"\nimport from H;\nimport from SingleInteger;\n#library Algorithms',1)
  start=client.index(' if c=0 then');end=client.index('\n}',start)
  client=client[:start]+' HM==HybridMultiplication(32@SingleInteger pretend Nat,64@SingleInteger pretend Nat,128@SingleInteger pretend Nat);sizeQuery:=size$MultiplyTest(HM);runProduct:=run$MultiplyTest(HM);'+client[end:]
 if ntt:
  client=client.replace('#library Algorithms', '#library NTT "ntt.ao"\nimport from NTT;\n#library Algorithms',1)
  start=client.index(' if c=0 then');end=client.index('\n}',start)
  client=client[:start]+' sizeQuery:=size$MultiplyTest(NTTMultiplication);runProduct:=run$MultiplyTest(NTTMultiplication);'+client[end:]
  client+='\nexport {kTransform:(DigitSpanRW,Boolean,Nat)->();kModularLoop:(Nat,Nat,Nat,Nat,Nat)->Nat;} to Foreign C;\nkTransform(x:DigitSpanRW,inv:Boolean,org:Nat):()==transform!(x,inv,org)$NTTMultiplication;\nkModularLoop(a:Nat,b:Nat,n:Nat,op:Nat,lanes:Nat):Nat==modularLoop(a,b,n,op,lanes)$NTTMultiplication;\n'
 (w/'karatsuba-code.as').write_text(client);run(w,'code',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm','karatsuba-code.as'])
 code=(w/'karatsuba-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
 driver=(base/'test/karatsuba-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)');(w/'driver.c').write_text(driver)
 cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 for s in providers:run(w,s+'-c',[*cc,*inst,'-c',s+'.c','-o',s+'.o'])
 shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run(w,'count',[*cc,'-c','storage-count.c','-o','count.o'])
 run(w,'link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
 data=str(len(cases))+'\n'+''.join(' '.join(map(str,[nx,ny,pad,c,local]+x+y))+'\n' for nx,ny,pad,c,local,x,y,e in cases);(w/'cases.txt').write_text(data)
 p=run(w,'oracle',[w/'check'],input=data);lines=p.stdout.splitlines();assert not p.stderr and len(lines)==len(cases),(len(lines),p.stdout[-1500:],p.stderr)
 allocations={};checks=0;maxratio=0
 for i,(line,case) in enumerate(zip(lines,cases)):
  nw,count,nbytes,queryCount,queryBytes,*got=map(int,line.split());
  nx,ny,pad,c,flags=case[:5];need=0
  leaf=32 if hybrid else c
  useKar=(64<=min(nx,ny)<128) if hybrid else (not ntt and c and min(nx,ny)>c)
  if useKar:
   longest=max(nx,ny);shorter=min(nx,ny);m=(longest+1)//2
   if shorter<=m:need=shorter+longest-m;longest=m
   while longest>leaf:longest=(longest+1)//2;need+=4*longest+1
  if useKar and flags&1:need+=nx+ny
  if ntt or (hybrid and min(nx,ny)>=128):
   p=field['p'];bits=(p-1).bit_length()-1;bits//=2
   if nx and ny:
    while True:
     ac=(64*nx+bits-1)//bits;bc=(64*ny+bits-1)//bits
     if min(ac,bc)*((1<<bits)-1)**2<p:break
     bits-=1
    length=1<<((ac+bc-2).bit_length());need=2*length+length//2
   if flags&1 and nx and ny:need+=nx+ny
  assert nw==need,(i,nw,need)
  if q==3:assert queryCount==0 and queryBytes==0
  assert got==case[-1],f'case {i} {case[:5]}';checks+=len(got);key='accumulate' if case[4] else 'overwrite';allocations[key]=max(allocations.get(key,0),nbytes);maxratio=max(maxratio,nw/max(1,max(case[:2])))
 if q==3 and not natural:assert not any(allocations.values()),allocations
 prefix='#include "axllib"\n#include "storage.as"\n#library KMLib "karatsuba.ao"\nimport from KMLib;\nimport from Nat,SingleInteger;\n'
 failures=[] if ntt or hybrid else [('cutoff','M==KaratsubaMultiplication(0@Nat); n:=workspaceSize(0@Nat,0@Nat)$M;','Karatsuba: cutoff must be positive'),('overflow','M==KaratsubaMultiplication(1@Nat); n:=workspaceSize(max@Nat,max@Nat)$M;','Karatsuba: workspace overflow')]
 for name,body,diagnostic in failures:
  (w/'algorithm-error.as').write_text(prefix+body+'\nprint<<"UNEXPECTED SUCCESS "<<format(n)$Nat<<newline;\n')
  run(w,'negative-compile-'+name,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fc','-Fx=algorithm-error','algorithm-error.as',*[s+'.o' for s in providers],'count.o'])
  p=run(w,'negative-'+name,[w/'algorithm-error'],required=False);assert p.stdout.startswith(diagnostic+'\n') and 'UNEXPECTED SUCCESS' not in p.stdout and not p.stderr,(name,p.stdout,p.stderr)
 checks+=len(failures)
 results.append(dict(q=q,contracts=len(cases),checks=checks,bytes=allocations,maxWorkspaceRatio=maxratio));print('PASS '+kind,results[-1],flush=True)
(base/'build'/(kind+('-'+tag if tag else'')+'-results.json')).write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')

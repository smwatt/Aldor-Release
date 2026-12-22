"""Public scalar clients at Q0/Q3, Python oracle and native allocation counters."""
from pathlib import Path
import json,math,os,random,re,shutil,subprocess,sys
if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
base=Path(__file__).resolve().parent.parent;root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
tag=next((a.split('=',1)[1]for a in sys.argv if a.startswith('--tag=')),'')
assert not tag or re.fullmatch(r'[A-Za-z0-9_.-]+',tag)
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core','classical-division','modular','ntt-field','ntt','hybrid-multiplication','recip-core','reciprocal-division','radix-parameters','radix-conversion','recursive-radix','hybrid-division','integer-core','integer-functions','new-integer']
TOP=int(re.search(r'topCutoff:Nat==(\d+)@SingleInteger',(base/'src/integer-core.as').read_text())[1])
B=1<<64;M=B-1;rng=random.Random(150015);cases=[]
def fmt(x,r):
 if r==10:return str(x)
 neg=x<0;x=abs(x);digits='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';s=''
 while x:s=digits[x%r]+s;x//=r
 return ('-' if neg else '')+('' if r==10 else str(r)+'r')+(s or '0')
def add(op,x=0,y=0,d=1,k=0,r=10,s=None):
 if op in [50,60]:v=x+y
 elif op in [51,61]:v=x-y
 elif op in [52,62]:v=x*y
 elif op in [53,63]:v=((x>y)-(x<y))*k
 elif op in [54,58,64,68]:v=(abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1)
 elif op in [55,65]:v=(abs(x)%abs(y))*(-1 if x<0 else 1)
 elif op in [56,66]:v=x%abs(y)
 elif op in [57,67]:
  v=x
  for _ in range(k):v=v*v+v+1
 elif op in [32,36,38,72,75,77]:v=(abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1)
 elif op in [33,37,39,73,76,78]:v=(abs(x)%abs(y))*(-1 if x<0 else 1)
 elif op in [34,40,74,79]:v=x%abs(y)
 elif op in [35,41]:v=math.gcd(x,y)
 elif op in [0,14]:v=x+y
 elif op in [1,15]:v=x-y
 elif op in [2,16,21,70,71]:v=x*y
 elif op==3:v=(abs(x)//d)*(-1 if x<0 else 1)
 elif op==4:v=(abs(x)%d)*(-1 if x<0 else 1)
 elif op==5:v=x<<k
 elif op==6:v=(abs(x)>>k)*(-1 if x<0 else 1)
 elif op==7:v=(x>y)-(x<y)
 elif op==8:v=-x
 elif op==9:v=abs(x)
 elif op==10:v=d if d<1<<63 else d-B
 elif op==11:v=d
 elif op==12:v=1
 elif op==13:
  v=x
  for _ in range(k):v=v*v+v+1
 elif op==19:v=y
 elif op==20:v=d if d<1<<63 else d-B
 elif op==31:v=int(min(d,k)>=TOP)
 elif op==29:v=((x>y)-(x<y))*k
 elif op==28:
  amount=d if d<1<<63 else d-B;v=x<<amount if amount>=0 else (abs(x)>>-amount)*(-1 if x<0 else 1)
 elif op==26:v=((k<<70)+3)**2-((k<<70)+3)
 elif op==24:v=(abs(x)>>(k*d))&((1<<d)-1) if k*d<abs(x).bit_length()+64 else 0
 else:v=x
 cases.append(dict(op=op,x=x,y=y,d=d,k=k,r=r,s=s or str(x),expected=fmt(v,r),value=v))
bounds=[0,1,-1,2**31-1,-2**31,2**31,-2**31-1,2**47-1,-2**47,2**47,-2**47-1,2**63-1,-2**63,2**64-1,-2**64+1,2**64,2**128-1,-2**128+1]
for x in bounds:
 for y in bounds:
  for op in [0,1,2,7]:add(op,x,y)
 for op in [8,9,18,27]:add(op,x,d=M)
 for amount in [0,1,-1,64,-64,-2**63]:add(28,x,d=amount% B)
 for d in [1,2,3,2**32+1,2**63,M]:
  for op in [3,4]:add(op,x,d=d)
 for k in [0,1,63,64,65,127,200]:
  for op in [5,6]:add(op,x,k=k)
for _ in range(180):
 x=rng.getrandbits(rng.choice([8,31,48,63,64,128,257,1024,4097]));y=rng.getrandbits(rng.choice([8,48,64,129,511,2048]));x*=rng.choice([-1,1]);y*=rng.choice([-1,1])
 for op in [0,1,2,7]:add(op,x,y)
 d=rng.randrange(1,B)
 for op in [3,4]:add(op,x,d=d)
for _ in range(80):
 x=rng.getrandbits(rng.randrange(1,1000));y=rng.getrandbits(rng.randrange(1,1000))
 for op in [14,16,17,25]:add(op,x,y)
 add(15,max(x,y),min(x,y))
for r in range(2,37):
 for bits in [0,1,64,127,513,2048]:
  x=rng.getrandbits(bits)*rng.choice([-1,1]);add(18,x,r=r,s=fmt(x,r));add(25,abs(x),r=r,s=fmt(abs(x),r))
for r in [2,8,16,32]:
 for n in [4097,16385]:
  x=rng.getrandbits(n);add(18,x,r=r,s=fmt(x,r))
for d in [0,1,2**31-1,2**31,2**63-1,2**63,M]:
 add(10,d=d);add(11,d=d)
 add(22,d if d<2**63 else d-B);add(23,d)
for x in [0,1,-1,2**31-1,-2**31]:add(20,d=x% B,k=1000)
for x in [1,2,2**80+7]:
 for k in [0,1,3,7]:add(13,x,k=k)
for c in [1,2]:
 for nx,ny in [(3,4),(31,31),(63,64),(64,64),(65,65),(80,137),(192,257),(17,300)]:add(21,rng.getrandbits(nx*64),-rng.getrandbits(ny*64),k=c)
for x,y in [(1,2),(2,1),(17,17),(-2,3),(-(1<<47),1),(-(1<<256),1<<257)]:add(29,x,y,k=100)
for n in [TOP-1,TOP,TOP+1,193,512]:
 for ratio in [1,4,16]:
  x=rng.getrandbits(n*64)|(1<<(n*64-1));y=rng.getrandbits(n*ratio*64)|(1<<(n*ratio*64-1))
  add(2,x,-y);add(16,x,y)
  for mode in [0,1,2]:add(21,x,y,k=mode)
for n in [1,32,TOP-1,TOP,TOP+1]:
 for other in [n,n*16]:add(31,d=n,k=other);add(31,d=other,k=n)
for width in [1,3,8,31,63,64]:
 for p in [0,1,2,17,M]:add(24,-(2**193+2**127+M),d=width,k=p)
add(12)
for k in [0,1,17,2**32+1]:add(26,k=k)
# Whitespace, signs, explicit sign after radix and continuations are shared grammar.
for s,v in [('  +000123',123),('16r-FF',-255),('-8r777',-511),('123_ 456',123456),('2r00000000',0),('-0',0)]:add(18,v,s=s)
add(19,0,8,k=3,s='  16rFF, tail');add(19,0,4,k=1,s='123,tail');add(30,255,k=5,s='junk16rFF,tail')
add(18,int('7'*4096),s='7'*4096);add(18,1,s='0'*4096+'1');add(25,0,s='-0')
# L1.6 public division/GCD, including every sign/storage combination.
for x in bounds:
 for y in bounds:
  if y:
   for op in [32,33,34,36,37]:add(op,x,y)
  add(35,x,y)
for _ in range(160):
 x=rng.getrandbits(rng.choice([48,64,129,256,513,2048,4096]))*rng.choice([-1,1])
 y=(rng.getrandbits(rng.choice([31,64,127,191,512,1024]))+1)*rng.choice([-1,1])
 for op in [32,33,34,35,36,37]:add(op,x,y)
 for op in [38,39,40,41]:add(op,abs(x),abs(y))
a,b=0,1
for i in range(1200):
 a,b=b,a+b
 if i in [0,1,2,90,300,600,1199]:
  add(35,a,b);add(35,-a,b);add(41,a,b)
for shift in range(64):
 y=(1<<(191-shift))+((1<<64)-1)*(1<<64)+1
 for x in [2*y-1,y*(B-1)+y-1]:
  for op in [32,33,34]:add(op,-x,y)
for x,y in [(0,0),(0,-(1<<256)),(-(1<<256),0),(1<<512,1<<320),((1<<521)-1,(1<<127)-1)]:add(35,x,y)
# The same public-only client function is exercised with all runtime storage
# configurations; no private representation fast path is substituted here.
clientPairs=[(123,77),(-123,77),(-2**47,-1),(2**47-1,-(2**47-1)),(2**47-1,2**47-1),(-2**47,2**47-1),
 (17,2**256+3),(2**256+3,17),(2**256+3,2**128+5),
 ((1<<(64*63))-1,(1<<(64*64))-17),((1<<(64*64))-1,(1<<(64*65))-17)]
for x,y in clientPairs:
 for op in [*range(50,57),58]:add(op,x,y,k=1)
 for op in [*range(60,67),68]:
  a,b=abs(x),abs(y)
  if op==61 and a<b:continue
  add(op,a,b,k=1)
for x,k in [(1,3),(2**47-1,2),(2**80+7,8)]:
 add(57,x,k=k);add(67,x,k=k)
# Force algorithms through the SAME ordinary public client, keeping experimental
# controls out of the public domains. Different signs, exact cancellation and
# allocated extents exercise common publication and Euclidean adjustment paths.
for mode in [1,2,3,4]:
 for nx,ny in [(3,2),(8,5),(17,8)]:
  a=rng.getrandbits(64*nx-1)|(1<<(64*nx-1));b=rng.getrandbits(64*ny-1)|(1<<(64*ny-1))
  for sx in [-1,1]:
   for sy in [-1,1]:
    x,y=sx*a,sy*b
    for op in [70,72,73,74,75,76]:add(op,x,y,k=mode)
  for op in [71,77,78,79]:add(op,a,b,k=mode)
# Balanced two-digit inputs exercise the one-word quotient scratch slot with
# both immediate and allocated results, including every existing forced mode.
for mode in [1,2,3,4]:
 for a,b in [(B**2-1,B),(B**2-1,B**2-2)]:
  for sx in [-1,1]:
   for sy in [-1,1]:
    for op in [72,73,74,75,76]:add(op,sx*a,sy*b,k=mode)
  for op in [77,78,79]:add(op,a,b,k=mode)
# Independent expected boundary choices; diagnostics avoid putting multi-million
# bit decimal formatting into routine regression. Public execution is also
# checked with entry counters in the separate crossover/holdout benchmark.
for n,chosen in [(0,0),(1,0),(63,1),(64,2),(32767,2),(32768,3),(32769,3)]:
 for nx,ny in [(n,n),(n,n*32),(n*32,n)]:add(81,chosen,d=nx,k=ny)
for ny in [8191,8192,8193,32767,32768,32769,65536]:
 for difference in [16383,16384,16385,max(16384,ny//2)-1,max(16384,ny//2),max(16384,ny//2)+1]:
  nx=ny+difference
  for onlyR in [0,1]:add(82,4 if ny>=8192 and difference>=max(16384,ny//2) else 1,onlyR,d=nx,k=ny)
for nx,ny in [(0,8192),(10,8192),(100,1),(100,0)]:add(82,0,d=nx,k=ny)
commands=[];results=[]
def run(w,label,args,required=True,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,capture_output=True,text=True,timeout=(900 if label=='oracle' and '--extended' in sys.argv else 180),**kw);commands.append(dict(cwd=str(w),argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 if required and p.returncode:raise RuntimeError(label+': '+(p.stdout+p.stderr)[-2000:])
 return p
policies=[(3,False),(3,True),(0,True)] if '--all' in sys.argv else [(3,False)]
allCases=cases
for q,boundary in policies:
 cases=allCases if q==3 or '--extended' in sys.argv else [t for t in allCases if (abs(t['x']).bit_length()//64+1)*(abs(t['y']).bit_length()//64+1)<=65536 and len(t['s'])<=4096 and not (t['op'] in [35,41] and max(abs(t['x']).bit_length(),abs(t['y']).bit_length())>256)]
 w=base/'build'/f'bigint{("-"+tag)if tag else""}-Q{q}{"-boundary" if boundary else ""}';w.mkdir(exist_ok=True)
 for s in providers+['storage','span-rep','integer-rep','modular-body','ntt-kernel']:shutil.copyfile(base/'src'/(s+'.as'),w/(s+'.as'))
 for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])
 for s in ['bigint-producer','bigint-client','bigint-controls','arithmetic-client','category-producer']:
  shutil.copyfile(base/'test'/(s+'.as'),w/(s+'.as'));run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}',*(['-Qno-inline'] if boundary else []),'-Fao','-Fc','-Ffm',s+'.as'])
 code=(w/'bigint-client.c').read_text();ctrl=(w/'bigint-controls.c').read_text()
 def symbols(s):return re.search(r'\b(INIT__0_\w+)\(void\)',s)[1],re.search(r'extern FiClos (G_\w+);',s)[1]
 init,glob=symbols(code);ci,cg=symbols(ctrl)
 driver=(base/'test/bigint-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)').replace('CONTROLS_DECLARATIONS',f'extern int {ci}(void);extern FiClos {cg};').replace('CONTROL_INIT()',ci+'()').replace('CONTROL_INITIALIZE',f'((void(*)(FiEnv)){cg}->prog->fun)({cg}->env)');(w/'driver.c').write_text(driver)
 profile=dict(line.split('=',1)for line in (root/'.aldor-build-profile').read_text().splitlines()if'='in line)
 cc=[os.environ.get('HOST_CC',profile['cc']),'-std=c99','-O3','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0AllocScalar=storageScalarAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 for s in providers+['bigint-producer','bigint-controls','arithmetic-client','category-producer']:
  native=s+'.c'
  if s=='integer-core':
   instrumented='extern unsigned long integerCalls[16],storageCounts[32],stoBytesAlloc,gcdLoopObjects,gcdLoopBytes;\nstatic unsigned long testAllocTotal(void){unsigned long s=0;for(int i=0;i<32;++i)s+=storageCounts[i];return s;}\n'+(w/native).read_text()
   for index,name in [(0,'sum'),(1,'product'),(1,'productMode'),(2,'promoteProduct'),(3,'fromSigned'),(5,'gcdPrepared_BANG_'),(6,'promoteSigned'),(7,'compare'),(8,'modulus')]:
    pattern=r'(\nCF\d+_'+name+r'\([^;]*?\n\{)'
    entries=re.findall(pattern,instrumented,flags=re.S)
    if name=='sum' and len(entries)==2:
     # Retained three-argument entry plus the shared checked four-argument
     # body. Count every actual entry, including compatibility forwarding.
     assert {len(set(re.findall(r'\bP(\d+)_',s)))for s in entries}=={3,4}
    else:assert len(entries)==1,(name,len(entries))
    instrumented,n=re.subn(pattern,lambda m:m[0]+f'\n ++integerCalls[{index}];',instrumented,flags=re.S);assert n==len(entries),(name,n)
   divPattern=r'(\nCF\d+_(?:divide|quotient|remainder)\((?=[^;]*P1_y)[^;]*?\n\{)'
   instrumented,n=re.subn(divPattern,lambda m:m[0]+'\n ++integerCalls[4];',instrumented,flags=re.S);assert n==3,('division entry probes',n)
   pattern=r'(\nCF\d+_gcdPrepared_BANG_\([^;]*?\n\{)(.*?)(\n\})'
   def probeGcd(m):
    body=m[2];body=re.sub(r'(^[ \t]*return )',r'        gcdLoopObjects=testAllocTotal()-probeObjects;gcdLoopBytes=stoBytesAlloc-probeBytes;\n\1',body,flags=re.M)
    return m[1]+'\n unsigned long probeObjects=testAllocTotal(),probeBytes=stoBytesAlloc;'+body+m[3]
   instrumented,n=re.subn(pattern,probeGcd,instrumented,flags=re.S);assert n==1
   native='integer-core-count.c';(w/native).write_text(instrumented)
  run(w,s+'-c',[*cc,*inst,'-c',native,'-o',s+'.o'])
 shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run(w,'count',[*cc,'-c','storage-count.c','-o','count.o'])
 run(w,'link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers+['bigint-producer','bigint-controls','arithmetic-client','category-producer']],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
 (w/'cases.json').write_text(json.dumps(cases)+'\n')
 shutil.copyfile(base/'test/bigint-program.as',w/'bigint-program.as')
 run(w,'program-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',*(['-Qno-inline'] if boundary else []),'-Fao','-Fc','-Ffm','-Fx=program','bigint-program.as',*[s+'.o' for s in providers+['bigint-producer']],'count.o'])
 for fixture in ['category-test','math-program']:
  shutil.copyfile(base/'test'/(fixture+'.as'),w/(fixture+'.as'))
  run(w,fixture+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',*(['-Qno-inline'] if boundary else []),'-Fao','-Fc','-Ffm','-Fx='+fixture,fixture+'.as',*[s+'.o' for s in providers+['category-producer']],'count.o'])
  p=run(w,fixture,[w/fixture]);expected='PASS category storage' if fixture=='category-test' else 'PASS public mathematics and character-only streams'
  assert p.stdout==expected+'\n' and not p.stderr,(fixture,p.stdout,p.stderr)
 for seed,n in [(1,3),(-2,5),(2**80+7,8)]:
  expected=seed
  for _ in range(n):expected=expected*expected+expected+1
  p=run(w,'program-'+str(n),[w/'program',str(seed),str(n)]);assert p.stdout==str(expected)+'\n' and not p.stderr
 data=str(len(cases))+'\n'+''.join('|'.join(map(str,[t['op'],t['s'],t['y'],t['d'],t['k'],t['r']]))+'\n' for t in cases);(w/'cases.txt').write_text(data)
 p=run(w,'oracle',[w/'check'],input=data);lines=p.stdout.splitlines();assert not p.stderr and len(lines)==len(cases),(len(lines),len(cases),p.stdout[-2000:],p.stderr)
 allocations={};checks=0
 for i,(line,t) in enumerate(zip(lines,cases)):
  fields=line.split('|');out=fields[0];count,nbytes,gen,small,cap,used,bits=map(int,fields[1:8]);originalX,originalY=fields[8:10];coreCalls=list(map(int,fields[10:]))
  assert out==t['expected'],f'case {i} {t} got {line}'
  if t['op'] not in [19,30]:assert originalX==str(t['x']),f'operand x {i}'
  assert originalY==str(t['y']),f'operand y {i}'
  assert bits==abs(t['value']).bit_length()
  assert used<=cap if cap else bits<=64
  if t['value']==0:assert small==1
  if q==3 and t['op'] in [70,71]:
   assert count==(1 if t['k']==1 else 2),(i,t,count,'forced public multiplication allocation')
  if q==3 and 72<=t['op']<=79:
   # Quotient-only packs discarded divisor/workspace storage. The
   # quotient is separate unless its planned extent is one digit; then its
   # scalar result is copied from scratch or represented immediately.
   nq=(abs(t['x']).bit_length()+63)//64-(abs(t['y']).bit_length()+63)//64+1
   expectedCount=(1 if nq==1 and small else 2) if t['op'] in [72,77] else (3 if t['op'] in [75,76] else 2)
   assert count==expectedCount,(i,t,count,'forced public division allocation')
  checks+=8;key=f"{t['op']}:{'small' if small else 'heap'}";entry=allocations.setdefault(key,dict(count=0,bytes=0));entry['count']=max(entry['count'],count);entry['bytes']=max(entry['bytes'],nbytes)
 failures=[('18|2r2|0|1|0|10','number: digit outside radix'),('18|37r1|0|1|0|10','number: radix must be 2..36'),('18|123.|0|1|0|10','Integer: floating syntax'),('18|1e+|0|1|0|10','number: missing exponent'),('18|123x|0|1|0|10','Integer: unconsumed input'),('18|1_|0|1|0|10','number: unfinished continuation'),('25|-1|0|1|0|10','Natural: negative input'),('15|1|2|1|0|10','Natural: negative difference'),('17|-1|0|1|0|10','Natural: negative conversion'),('3|123|0|0|0|10','Integer: division by zero'),('22|9223372036854775808|0|1|0|10','Integer: not representable as Int'),('23|-1|0|1|0|10','Integer: not representable as Nat')]+[(str(op)+'|123|0|1|0|10','Integer: division by zero') for op in [32,33,34,36,37,38,39,40]]
 for fi,(case,diagnostic) in enumerate(failures):
  p=run(w,'negative-'+str(fi),[w/'check'],input='1\n'+case+'\n',required=False);assert p.stdout==diagnostic+'\n' and not p.stderr,(case,p.stdout,p.stderr)
 checks+=len(failures)
 results.append(dict(q=q,boundary=boundary,cases=len(cases),checks=checks,allocations=allocations));print('PASS public bigint',q,boundary,len(cases),'contracts',checks,'checks',flush=True)
 run(w,'assembly',['/usr/bin/otool','-tvV','check'])
(base/'build'/('bigint'+('-'+tag if tag else'')+'-results.json')).write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')

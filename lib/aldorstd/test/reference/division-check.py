"""Generic DivideAlgorithm oracle: normalized division, exact workspace and guards."""
from pathlib import Path
import json,os,random,re,shutil,subprocess,sys
base=Path(__file__).resolve().parent.parent;root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
providers=['number-scan','scalar-support','fixed-integer','index-digit','new-array','span','digit-arithmetic','arithmetic-algorithms','classical-multiplication','karatsuba-core','karatsuba','division-core','classical-division']
reciprocal='--reciprocal' in sys.argv
nttMultiplier='--ntt-multiplier' in sys.argv
hybridMultiplier='--hybrid-multiplier' in sys.argv
if hybridMultiplier:nttMultiplier=True
if nttMultiplier and not reciprocal:raise SystemExit('--ntt-multiplier requires --reciprocal')
if nttMultiplier:providers+=['modular','ntt-field','ntt']
if hybridMultiplier:providers+=['hybrid-multiplication']
if reciprocal:providers+=['recip-core','reciprocal-division']
kind='reciprocal' if reciprocal else 'division'
if nttMultiplier:kind+='-hybrid' if hybridMultiplier else '-ntt'
B=1<<64;mask=B-1;G=0xfedcba9876543210;rng=random.Random(160064);pairs=[]
for y in [1,2,B-1,B,B+1,B*B-1,(B//2)*B+B-1,(B//2)*B*B+1]:
 for x in [0,1,y-1,y,y+1,2*y-1,y*B-1,y*(B-1)+y//2]:pairs.append((x,y))
for shift in range(64):
 y=(1<<(191-shift))+(B-1)*B+1
 for x in [2*y-1,y*(B-1)+y-1]:pairs.append((x,y))
for _ in range(160):
 ny=rng.choice([1,2,3,4,8,17,32]);nx=rng.choice([1,ny,ny+1,ny*2,ny*4])
 y=rng.getrandbits(ny*64-1)+1;x=rng.getrandbits(nx*64)
 pairs.append((x,y))
pairs.append(((B*B-1)**2,B*B-1)) # targeted low reciprocal estimate, including Q0
cases=[]
for ci,(x,y) in enumerate(pairs):
 for cfg in range(2):
  for only in range(2):
   nx=(x.bit_length()+63)//64;ny=(y.bit_length()+63)//64
   lx=nx+(ci%3);ly=ny+((ci//3)%3);pad=ci%2;nq=(nx-ny+1 if x>=y else 0)+pad;nr=min(nx,ny)+pad
   a=[rng.getrandbits(64) for _ in range(lx+6)];b=[rng.getrandbits(64) for _ in range(ly+8)]
   a[2:2+lx]=[(x>>(64*i))&mask for i in range(lx)];b[3:3+ly]=[(y>>(64*i))&mask for i in range(ly)]
   q,r=divmod(x,y);flags=only+(ci%2)*2+cfg*4
   expected=a+b+[G]*4+([G]*nq if only else [(q>>(64*i))&mask for i in range(nq)])+[G]*6+[G]*4+[(r>>(64*i))&mask for i in range(nr)]+[G]*6+[G]*12
   cases.append((lx,ly,nq,nr,flags,a,b,expected))
# Read-only overlap with unrelated absolute starting indices.
for ci in range(24):
 lx=12;ly=7;a=[rng.getrandbits(64) for _ in range(lx+6)];b=[rng.getrandbits(64) for _ in range(ly+8)]
 x=sum(a[2+i]<<(64*i) for i in range(lx));y=sum(a[3+i]<<(64*i) for i in range(ly));q,r=divmod(x,y)
 nq=lx-ly+2;nr=ly+1;flags=(ci%2)+2*((ci//2)%2)+4*((ci//4)%2)+8
 expected=a+b+[G]*4+([G]*nq if flags&1 else [(q>>(64*i))&mask for i in range(nq)])+[G]*6+[G]*4+[(r>>(64*i))&mask for i in range(nr)]+[G]*6+[G]*12
 cases.append((lx,ly,nq,nr,flags,a,b,expected))
commands=[];results=[]
def run(w,label,args,required=True,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180,**kw);commands.append(dict(cwd=str(w),argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 if required and (p.returncode or p.stderr):raise RuntimeError(label+': '+(p.stdout+p.stderr)[-2500:])
 return p
allCases=cases
for q in ([3,0] if '--all' in sys.argv else [3]):
 cases=allCases if q==3 else [c for c in allCases if max(c[:2])<=9]
 w=base/'build'/f'{kind}-Q{q}';w.mkdir(exist_ok=True)
 for s in providers+['storage','span-rep']+(['modular-body','ntt-kernel'] if nttMultiplier else []):shutil.copyfile(base/'src'/(s+'.as'),w/(s+'.as'))
 # Test-only source instrumentation follows the archive's coverage counters.
 # Production sources/benchmarks have no per-digit counters or extra exports.
 if reciprocal:
  p=w/'recip-core.as';s=p.read_text().replace(' workspaceSize:', ' point:Nat->Nat;\n workspaceSize:',1)
  s=s.replace(' Bits ==>',' local iterations:Nat:=0;local invFixes:Nat:=0;local qFixes:Nat:=0;\n point(i:Nat):Nat==if i=0 then iterations else if i=1 then invFixes else qFixes;\n Bits ==>',1)
  s=s.replace('  nx:=significantDigits','  free iterations,invFixes,qFixes;iterations:=0;invFixes:=0;qFixes:=0;\n  nx:=significantDigits',1)
  s=s.replace('  -- INVERSE-TRACE','  free iterations,invFixes;\n  -- INVERSE-TRACE')
  s=s.replace('   carry:=add!(zv,correction','   iterations:=iterations+1;carry:=add!(zv,correction')
  s=s.replace('fixes:=fixes+1;','fixes:=fixes+1;invFixes:=max(invFixes,fixes);')
  s=s.replace('    ignore:=sub!(uv,yv','    qFixes:=qFixes+1;ignore:=sub!(uv,yv');p.write_text(s)
 else:
  p=w/'division-core.as';s=p.read_text().replace(' workspaceSize:', ' point:Nat->Nat;\n workspaceSize:',1)
  s=s.replace(' Bits ==>',' local clamps:Nat:=0;local corrections:Nat:=0;local addbacks:Nat:=0;\n point(i:Nat):Nat==if i=0 then clamps else if i=1 then corrections else addbacks;\n Bits ==>',1)
  s=s.replace('  nx:=significantDigits','  free clamps,corrections,addbacks;clamps:=0;corrections:=0;addbacks:=0;\n  nx:=significantDigits',1)
  s=s.replace('if high=head then {qhat:=','if high=head then {clamps:=clamps+1;qhat:=')
  s=s.replace('qhat:=qhat-1;old:=','corrections:=corrections+1;qhat:=qhat-1;old:=')
  s=s.replace('qhat:=qhat-1;carry:=','addbacks:=addbacks+1;qhat:=qhat-1;carry:=');p.write_text(s)
 for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])
 code=(base/'test/division-code.as').read_text()
 if reciprocal:
  code=code.replace('#library CD "classical-division.ao"','#library CD "reciprocal-division.ao"\n#library Trace "recip-core.ao"\nimport from Trace;').replace('ClassicalDivision(','ReciprocalDivision(')
  code=code.replace('local configuredK:Boolean:=false;','local configuredK:Boolean:=false;local pointRead:Nat->Nat;')
  code=code.replace('free sizeQuery,runDivision,configuredK;','free sizeQuery,runDivision,configuredK,pointRead;')
  code=code.replace('if k then {sizeQuery:=','if k then {pointRead:=point$ReciprocalCore(KaratsubaMultiplication(32@SingleInteger pretend Nat));sizeQuery:=').replace('else {sizeQuery:=','else {pointRead:=point$ReciprocalCore(ClassicalMultiplication);sizeQuery:=')
  code+='\nexport {dTrace:Nat->Nat;} to Foreign C;\ndTrace(i:Nat):Nat==pointRead(i);\n'
  if nttMultiplier:
   code='#library NTT "ntt.ao"\nimport from NTT;\n'+code
   code=code.replace('KaratsubaMultiplication(32@SingleInteger pretend Nat)','NTTMultiplication')
   if hybridMultiplier:
    code='#library H \"hybrid-multiplication.ao\"\nimport from H;\n'+code
    code=code.replace('NTTMultiplication','HybridMultiplication(8@SingleInteger pretend Nat,16@SingleInteger pretend Nat,32@SingleInteger pretend Nat)')
 else:code+='\n#library Trace "division-core.ao"\nimport from Trace;\nexport {dTrace:Nat->Nat;} to Foreign C;\ndTrace(i:Nat):Nat==point(i)$ClassicalDivisionCore;\n'
 (w/'division-code.as').write_text(code);run(w,'code',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm','division-code.as'])
 code=(w/'division-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
 driver=(base/'test/division-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)').replace('TRACE_DECLARATIONS','extern FiWord dTrace(FiWord);').replace('TRACE_READ','for(unsigned t=0;t<3;++t)trace[t]=(uintptr_t)dTrace(W(t));');(w/'driver.c').write_text(driver)
 cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 for s in providers:run(w,s+'-c',[*cc,*inst,'-c',s+'.c','-o',s+'.o'])
 shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');run(w,'count',[*cc,'-c','storage-count.c','-o','count.o'])
 run(w,'link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
 data=str(len(cases))+'\n'+''.join(' '.join(map(str,[*c[:5],*c[5],*c[6]]))+'\n' for c in cases);(w/'cases.txt').write_text(data)
 p=run(w,'oracle',[w/'check'],input=data);lines=p.stdout.splitlines();assert len(lines)==len(cases),(len(lines),len(cases),p.stdout[-1500:])
 checks=0;maxbytes=0;coverage=[0,0,0]
 for i,(line,c) in enumerate(zip(lines,cases)):
  nw,ac,ab,qbytes,cl,co,ad,*got=map(int,line.split());lx,ly=c[:2]
  if not reciprocal:assert nw==(0 if lx==0 or ly<=1 else lx+1)
  else:assert co<=2,('reciprocal correction bound',i,co)
  assert got==c[-1],('division case',i,c[:5],got,c[-1]);checks+=len(got)
  if q==3 and '--allocation-diagnostic' not in sys.argv:assert ac==0 and ab==0 and qbytes==0,(i,ac,ab,qbytes)
  maxbytes=max(maxbytes,ab);coverage=[coverage[j]+v for j,v in enumerate([cl,co,ad])]
 assert all(coverage),coverage
 errorCode=(base/'test/division-errors.as').read_text()
 if reciprocal:errorCode=errorCode.replace('classical-division.ao','reciprocal-division.ao').replace('ClassicalDivision(','ReciprocalDivision(').replace('workspaceSize(max@Nat,2@Nat)','workspaceSize(1@Nat,max@Nat)')
 (w/'division-errors.as').write_text(errorCode)
 run(w,'errors-compile',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fx=errors','division-errors.as',*[s+'.o' for s in providers],'count.o'])
 for name,message in [('zero','division by zero'),('quotient','insufficient quotient'),('remainder','insufficient remainder'),('workspace','insufficient workspace'),('overflow','workspace overflow')]:
  p=run(w,'error-'+name,[w/'errors',name],required=False)
  assert p.stdout.startswith(('ReciprocalDivision: ' if reciprocal else 'ClassicalDivision: ')+message+'\n') and 'UNEXPECTED SUCCESS' not in p.stdout and not p.stderr,(name,p.stdout,p.stderr)
 checks+=5
 results.append(dict(q=q,contracts=len(cases),checks=checks,maxBytes=maxbytes,coverage=dict(zip(['clamped','corrected','addback'],coverage))))
 print('PASS '+kind+(' arithmetic only / allocation diagnostic' if '--allocation-diagnostic' in sys.argv else ''),results[-1],flush=True)
 run(w,'assembly',['/usr/bin/otool','-tvV','check'])
(base/'build'/(kind+'-results.json')).write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')

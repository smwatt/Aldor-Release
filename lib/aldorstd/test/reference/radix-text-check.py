"""Large public text round trips, positional contract and matched IO measurements."""
from pathlib import Path
import ast,hashlib,json,os,random,re,shutil,statistics,subprocess,sys
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
base=Path(__file__).resolve().parent.parent;root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
tag=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--tag=')),'radix-text')
source=next((Path(a.split('=',1)[1]).resolve() for a in sys.argv if a.startswith('--source=')),base/'src')
textGroup=int(next((a.split('=',1)[1] for a in sys.argv if a.startswith('--text-group=')),'0'))
assert not textGroup or ('--bench' in sys.argv and textGroup in [9,18,19])
w=base/'build'/tag;w.mkdir(exist_ok=True);commands=[]
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
tree=ast.parse((base/'test/radix-public-check.py').read_text());providers=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='providers' for t in n.targets))
def run(label,args,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=900,**kw);commands.append(dict(argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 assert p.returncode==0 and not p.stderr,(label,p.returncode,(p.stdout+p.stderr)[-3000:]);return p
if '--reuse' not in sys.argv:
 for s in providers+['storage','span-rep','integer-rep','modular-body','ntt-kernel']:shutil.copyfile(source/(s+'.as'),w/(s+'.as'))
 for s in providers:run(s,[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm',s+'.as'])
 shutil.copyfile(base/'test/radix-text.as',w/'radix-text.as');run('client',[root/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm','radix-text.as'])
 c=(w/'radix-text.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
 (w/'driver.c').write_text((base/'test/radix-text-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)'))
 cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')];inst=['-Dfi0Alloc=storageAlloc','-Dfi0RecAlloc=storageRecAlloc','-DfiClosMakeFun=storageClosMake']
 for s in providers:
  native=s+'.c'
  if s=='recursive-radix':
   c='extern unsigned long integerCalls[16];\n'+(w/native).read_text()
   for index,name in [(14,'into_BANG_'),(15,'from_BANG_')]:
    c,n=re.subn(r'(\nCF\d+_'+name+r'\([^;]*?\n\{)',lambda m:m[0]+f'\n ++integerCalls[{index}];',c,flags=re.S);assert n==1,(name,n)
   native='recursive-radix-count.c';(w/native).write_text(c)
  run(s+'-c',[*cc,*inst,'-c',native,'-o',s+'.o'])
 run('count',[*cc,'-c',base/'test/storage-count.c','-o','count.o']);run('link',[*cc,*inst,'driver.c',*[s+'.o' for s in providers],'count.o','-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
else:
 for s in providers:assert (w/(s+'.as')).read_bytes()==(source/(s+'.as')).read_bytes(),'sources changed: rebuild'
 assert (w/'radix-text.as').read_bytes()==(base/'test/radix-text.as').read_bytes(),'client changed: rebuild'
 c=(w/'radix-text.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
 driver=(base/'test/radix-text-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)')
 assert (w/'driver.c').read_text()==driver,'driver changed: rebuild'
digits='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';rng=random.Random(18001818)
def fmt(x,b):
 sign='-' if x<0 else '';v=abs(x)
 if b==10:return str(x)
 if b==16:return sign+'16r'+format(v,'X')
 out=[]
 while v:v,a=divmod(v,b);out.append(digits[a])
 return sign+str(b)+'r'+(''.join(reversed(out)) or '0')
cases=[]
for b in [2,3,8,10,16,32,36]:
 sizes=[0,47,65,4097,32769] if b in [2,8,16,32] else [0,47,65,4097,32769,65539]
 for bits in sizes:
  x=(rng.getrandbits(bits-1)|(1<<(bits-1))) if bits else 0
  for nat in [0,1]:
   value=-x if not nat and bits%2 else x;canonical=fmt(value,b)
   sign='-' if value<0 else '+';body=canonical.lstrip('-');prefix=''
   if 'r' in body:prefix,body=body.split('r');prefix+='r'
   # Existing Aldor underscores, leading zeros and a separate scanner sign.
   token=sign+prefix+'000'+('_'.join(body[j:j+7] for j in range(0,len(body),7)))
   text='prefix '+token+' tail';cases.append(dict(nat=nat,base=b,bits=bits,input=text,position=8,next=8+len(token),expected=canonical,hex=fmt(value,16),samples=1,mask=7))
if '--bench' in sys.argv:
 cases=[]
 for b in [10,3,36,16]:
  for bits in [8192,65536,262144,1048576]:
   x=rng.getrandbits(bits-1)|(1<<(bits-1));s=fmt(x,b)
   cases.append(dict(nat=1,base=b,bits=bits,input=s,position=1,next=len(s)+1,expected=s,hex=fmt(x,16),samples=5,mask=7 if bits<=65536 else 5))
else:
 # Actual public dispatch immediately around both top cutoffs and both leaves.
 for groups in [31,32,33,511,512,513]:
  x=10**(19*(groups-1))+7;s=str(x)
  cases.append(dict(nat=1,base=10,bits=x.bit_length(),input=s,position=1,next=len(s)+1,expected=s,hex=fmt(x,16),samples=1,mask=7))
 for capacity in [95,96,97]:
  x=(1<<(63*(capacity-1)))+7;s=str(x)
  cases.append(dict(nat=0,base=10,bits=x.bit_length(),input=s,position=1,next=len(s)+1,expected=s,hex=fmt(x,16),samples=1,mask=7))
if '--bench-base=10' in sys.argv:
 assert '--bench' in sys.argv
 # Filter after generation to preserve the original deterministic operand stream.
 cases=[c for c in cases if c['base']==10]
rows=[]
groupedControls=[]
if '--bench' not in sys.argv:
 for b in [3,10,36]:
  upper=b.bit_length();edge=(62*64)//upper+1
  for n in sorted({511,512,513,edge-1,edge,edge+1,(63*64)//upper+1}):
   x=b**n-1;groupedControls.append(dict(base=b,groups=n,hex=fmt(x,16),capacity=(n*upper+63)//64+1))
 data=str(len(groupedControls))+'\n'+''.join(f"{c['base']} {c['groups']}\n{c['hex']}\n" for c in groupedControls)
 out=run('grouped-policy',[w/'check','groups'],input=data)
 for line,c in zip(out.stdout.splitlines(),groupedControls):
  ci,ic,oc=map(int,line.split());assert (ic,oc)==(int(c['groups']>=512 and c['capacity']>=64),0),(c,ic,oc)
 assert len(out.stdout.splitlines())==len(groupedControls)
outputControls=[]
if '--bench' not in sys.argv:
 for d in [3,10,36]:
  for n in [23,24,25]:outputControls.append(dict(radix=d,words=n))
 for d in [0,2,16,1<<32]:outputControls.append(dict(radix=d,words=129))
 for c in outputControls:
  x=(1<<(64*(c['words']-1)))+7;d=c['radix'] or (1<<64);t=0
  while x:x//=d;t+=1
  c['length']=t
 data=str(len(outputControls))+'\n'+''.join(f"{c['radix']} {c['words']}\n{c['length']}\n" for c in outputControls)
 out=run('output-policy',[w/'check','output'],input=data)
 assert len(out.stdout.splitlines())==len(outputControls)
 for line,c in zip(out.stdout.splitlines(),outputControls):
  ci,ic,oc=map(int,line.split());binary=c['radix']==0 or c['radix']&(c['radix']-1)==0
  assert (ic,oc)==(0,int(not binary and c['words']>=24)),(c,ic,oc)
for ci,t in enumerate(cases):
 data='1\n'+' '.join(map(str,[t[k] for k in ['nat','base','position','next','samples','mask']]))+'\n'+t['input']+'\n'+t['expected']+'\n'+t['hex']+'\n'
 out=run('case-'+str(ci),[w/'check'],input=data)
 local={}
 for line in out.stdout.splitlines():
  _,mode,sample,direction,ns,objects,ab,rb,rss,ic,oc,gcs,gct=map(int,line.split())
  beta=1<<64;d=1;k=0
  while d*t['base']<=beta:d*=t['base'];k+=1
  if textGroup and t['base']==10:k=textGroup;d=10**k
  binary=t['base']&(t['base']-1)==0
  text=t['expected'].lstrip('-');text=text.split('r')[-1];groups=(len(text)+k-1)//k
  wantIn=direction and not binary and groups>1 and (mode==2 or(mode==0 and groups>=512))
  capacity=(t['bits']+d.bit_length()-2)//(d.bit_length()-1) if t['bits'] else 1
  wantOut=not direction and not binary and t['bits']>64 and(mode==2 or(mode==0 and capacity>=96))
  assert (ic,oc)==(int(wantIn),int(wantOut)),(ci,t['base'],t['bits'],mode,direction,ic,oc,wantIn,wantOut)
  r=local.setdefault((mode,direction),dict(case=ci,mode=mode,direction=direction,samples=[]));r['samples'].append(dict(ns=ns,objects=objects,allocatedBytes=ab,requestedBytes=rb,peakRSS=rss,inputCalls=ic,outputCalls=oc,gcCount=gcs,gcMillis=gct))
 for r in local.values():
  ns=[s['ns'] for s in r['samples']];r.update(median_ns=statistics.median(ns),min_ns=min(ns),max_ns=max(ns));rows.append(r)
 if '--bench' in sys.argv:print(t['base'],t['bits'],[(r['mode'],r['direction'],round(r['median_ns']/1e6,3)) for r in local.values()],flush=True)
label='bench' if '--bench' in sys.argv else 'test'
(w/(label+'-results.json')).write_text(json.dumps(dict(root=str(root.resolve()),textGroupOverride=textGroup,sourceHashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in w.glob('*.as')},driverSHA256=hashlib.sha256((w/'driver.c').read_bytes()).hexdigest(),cases=cases,groupedControls=groupedControls,outputControls=outputControls,rows=rows,commands=commands),indent=2)+'\n')
run(label+'-assembly',['/usr/bin/otool','-tvV','check']);print('PASS public text',len(cases),'shapes;',len(rows),'algorithm/direction configurations;',len(groupedControls)+len(outputControls),'small-radix dispatch controls; exact native-hex/value/text/positions')

"""Public mathematical operations against Python, Q3 and a Q0/no-inline control."""
from pathlib import Path
import ast,json,math,os,random,re,shutil,subprocess,sys
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(0)
base=Path(__file__).resolve().parent.parent;root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
tree=ast.parse((base/'test/radix-public-check.py').read_text());providers=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='providers' for t in n.targets))
rng=random.Random(180081);cases=[];commands=[];results=[]
def rootfloor(x,k):
 if x<0:
  q=rootfloor(-x,k);return -q if q**k==-x else -q-1
 if x<2 or k==1:return x
 if k>=x.bit_length():return 1
 lo=0;hi=1<<((x.bit_length()+k-1)//k)
 while lo+1<hi:
  m=(lo+hi)//2
  if m**k<=x:lo=m
  else:hi=m
 return lo

def add(op,x=0,y=0,z=0,k=0,nat=0):
 a=b=c=0
 if op in [0,23]:a=x**(y if op==0 else k)
 elif op==1:a=pow(x,y,abs(z))
 elif op==2:a=math.gcd(x,y);b=c=None
 elif op==3:a=pow(x,-1,abs(y))
 elif op in [4,22]:a=math.isqrt(x);b=x-a*a if op==4 else 0
 elif op in [5,6]:
  a=rootfloor(x,k);b=x-a**k if op==5 else int((abs(x)<=1 and abs(a)<=1) or (k<abs(x).bit_length() and a**k==x))
 elif op==7:a=math.lcm(x,y)
 elif op==8:a=x&y
 elif op==9:a=x|y
 elif op==10:a=x^y
 elif op==11:a=~x
 elif op==12:a=(x>>k)&1
 elif op==13:a=x|(1<<k)
 elif op==14:a=x&~(1<<k)
 elif op==15:a=x>>k
 elif op==17:a=x;b=max(1,(abs(x).bit_length()+7)//8)
 elif op==18:a=x//y
 elif op==19:a=int(x==y==0 or (x!=0 and y%x==0))
 elif op==20:a=math.factorial(x)
 elif op==21:a=x+1;b=x-1
 elif op==24:a=int(abs(x)==1)
 elif op==25:a=-k if y else k
 cases.append(dict(op=op,nat=nat,x=x,y=y,z=z,k=k,expected=[a,b,c]))
values=[0,1,-1,2,-2,2**47-1,-2**47,2**63-1,-2**63,2**64-1,-2**64,2**128,-2**128,2**257-1,-2**257+1]
for x in values+[rng.getrandbits(513)*rng.choice([-1,1]) for _ in range(24)]:
 for nat in [0,1]:
  if nat and x<0:continue
  for k in [0,1,7,8,31,63,64,65,127,128,257,512]:
   for op in [12,13,14,15]:add(op,x,k=k,nat=nat)
  for op in ([17,24] if x<0 else [4,17,22,24]):add(op,x,nat=nat)
  if not nat:add(11,x)
  if x or not nat:add(21,x,nat=nat)
  for degree in [1,2,3,5,17,63]:
   if x<0 and degree%2==0:continue
   for op in [5,6]:add(op,x,k=degree,nat=nat)
for x in values:
 for y in values:
  for nat in [0,1]:
   if nat and min(x,y)<0:continue
   for op in [2,7,8,9,10,19]:add(op,x,y,nat=nat)
for i in range(100):
 x=rng.getrandbits(rng.randrange(1,260))*rng.choice([-1,1]);y=rng.getrandbits(rng.randrange(1,260))*rng.choice([-1,1]) or 1
 add(2,x,y);add(18,x*y,y);add(7,x,y)
 if math.gcd(x,y)==1:add(3,x,y)
for x in [-33,-1,0,1,2,7,2**63+7,2**129+1]:
 for e in [0,1,2,3,17,64]:
  for op in [0,23]:add(op,x,e,k=e)
  for m in [1,2,-17,2**127-1,2**257+7]:add(1,x,e,m)
for n in [0,1,2,10,32,100,250]:add(20,n);add(20,n,nat=1)
for x in [0,1,2,7,-1,-2,-7]:
 for degree in [(1<<64)-1,(1<<63)+1]:add(6,x,k=degree)
for nat in [0,1]:
 for byte in [0,1,255]:
  for sign in [0,1]:
   if not(nat and sign and byte):add(25,y=sign,k=byte,nat=nat)

def hashvalue(x):
 h=int(x<0);v=abs(x)
 for _ in range((v.bit_length()+63)//64):
  d=v&((1<<64)-1);v>>=64
  for _ in range(8):h=(h*257+(d&255))%(1<<30);d>>=8
 return h

def run(w,label,args,**kw):
 args=list(map(str,args));p=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=240,**kw);commands.append(dict(cwd=str(w),argv=args,exit=p.returncode));(w/(label+'.out')).write_text(p.stdout);(w/(label+'.err')).write_text(p.stderr)
 assert p.returncode==0 and not p.stderr,(label,p.returncode,(p.stdout+p.stderr)[-3000:]);return p
for q in ([3,0] if '--all' in sys.argv else [3]):
 w=base/'build'/f'math-Q{q}';w.mkdir(exist_ok=True)
 for s in providers+['storage','span-rep','integer-rep','modular-body','ntt-kernel']:shutil.copyfile(base/'src'/(s+'.as'),w/(s+'.as'))
 for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])
 shutil.copyfile(base/'test/math-client.as',w/'math-client.as');run(w,'client',[root/'bin/aldor','-laxllib',f'-Q{q}',*(['-Qno-inline'] if q==0 else []),'-Fao','-Fc','-Ffm','math-client.as'])
 shutil.copyfile(base/'test/category-producer.as',w/'category-producer.as')
 run(w,'category-producer',[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','category-producer.as'])
 code=(w/'math-client.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1];glob=re.search(r'extern FiClos (G_\w+);',code)[1]
 (w/'driver.c').write_text((base/'test/math-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE',f'((void(*)(FiEnv)){glob}->prog->fun)({glob}->env)'))
 cc=['/usr/bin/clang','-std=c99','-O3','-I'+str(root/'include')]
 for s in providers:run(w,s+'-c',[*cc,'-c',s+'.c','-o',s+'.o'])
 run(w,'link',[*cc,'driver.c',*[s+'.o' for s in providers],'-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o','check'])
 run(w,'category-producer-c',[*cc,'-c','category-producer.c','-o','category-producer.o'])
 for fixture in ['category-test','math-program']:
  shutil.copyfile(base/'test'/(fixture+'.as'),w/(fixture+'.as'))
  run(w,fixture+'-compile',[root/'bin/aldor','-laxllib',f'-Q{q}',*(['-Qno-inline'] if q==0 else []),'-Fc','-Fao','-Fx='+fixture,fixture+'.as',*[s+'.o' for s in providers],'category-producer.o'])
  out=run(w,fixture,[w/fixture]);assert out.stdout==('PASS category storage' if fixture=='category-test' else 'PASS public mathematics and character-only streams')+'\n',out.stdout
 chosen=cases if q==3 else cases[::9]
 def data(cs):return str(len(cs))+'\n'+''.join('|'.join(str(t[k]) for k in ['op','nat','x','y','z','k'])+'\n' for t in cs)
 (w/'cases.json').write_text(json.dumps(chosen)+'\n');out=run(w,'oracle',[w/'check'],input=data(chosen));lines=out.stdout.splitlines();assert len(lines)==len(chosen),(len(lines),len(chosen),out.stdout[-2000:])
 for i,(line,t) in enumerate(zip(lines,chosen)):
  a,b,c,h=map(int,line.split('|'));x,y=t['x'],t['y']
  if t['op']==2:assert a==math.gcd(x,y) and a==b*x+c*y,(i,t,line)
  else:assert [a,b,c]==t['expected'],(i,t,line)
  assert h==hashvalue(x),(i,t,h,hashvalue(x))
 errors=[(dict(op=0,nat=0,x=2,y=-1,z=0,k=0),'Integer: negative exponent'),(dict(op=1,nat=0,x=2,y=-1,z=17,k=0),'Integer: negative exponent'),(dict(op=1,nat=0,x=2,y=1,z=0,k=0),'Integer: zero modulus'),(dict(op=3,nat=0,x=2,y=4,z=0,k=0),'Integer: inverse does not exist'),(dict(op=3,nat=0,x=2,y=0,z=0,k=0),'Integer: zero modulus'),(dict(op=4,nat=0,x=-1,y=0,z=0,k=0),'Integer: even root of negative value'),(dict(op=5,nat=0,x=4,y=0,z=0,k=0),'Integer: zero root degree'),(dict(op=5,nat=0,x=-8,y=0,z=0,k=2),'Integer: even root of negative value'),(dict(op=18,nat=0,x=4,y=3,z=0,k=0),'Integer: inexact quotient'),(dict(op=20,nat=0,x=-1,y=0,z=0,k=0),'Integer: negative factorial'),(dict(op=21,nat=1,x=0,y=0,z=0,k=0),'Natural: negative difference')]
 for i,(t,msg) in enumerate(errors):
  out=run(w,'error-'+str(i),[w/'check'],input=data([t]));assert out.stdout.splitlines()==[msg],(t,out.stdout)
 for nat,sign,byte,msg in [(0,0,256,'Invalid radix digit'),(0,1,(1<<64)-1,'Invalid radix digit'),(1,1,256,'Invalid radix digit'),(1,1,1,'Natural: negative conversion')]:
  t=dict(op=25,nat=nat,x=0,y=sign,z=0,k=byte)
  out=run(w,'serialization-error-'+str(len(errors)),[w/'check'],input=data([t]));assert out.stdout.splitlines()==[msg],(t,out.stdout)
  errors.append((t,msg))
 results.append(dict(q=q,cases=len(chosen),checks=4*len(chosen),errors=len(errors)));print('PASS mathematics',results[-1],flush=True)
 run(w,'assembly',['/usr/bin/otool','-tvV','check'])
(base/'build/L1.8-math-results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2)+'\n')

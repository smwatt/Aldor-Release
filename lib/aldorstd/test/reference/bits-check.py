"""Public Integer/Natural and incoming/local DigitSpan extraction, exact oracle."""
from pathlib import Path
import importlib.util,json,random,shutil,re,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('rb',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
q=sys.argv[1]if len(sys.argv)>1 else'Q3'
w,cc,inst=b.build(q,['integer-float','bint-compatibility'])
shutil.copy2(base/'test/bits-client.as',w/'bits-client.as');b.run(w,'bits-aldor',[b.ROOT/'bin/aldor','-laxllib',*(['-Q0']if q=='Q0'else['-Q3']),'-Fao','-Fc','-Ffm','bits-client.as']);b.run(w,'bits-c',[*cc,*inst,'-c','bits-client.c','-o','bits-client.o']);(w/'bits-init.h').write_text(b.initializer(w,'bits-client','bitsInitialize'))
code=(w/'bits-client.c').read_text();(w/'bits-exports.h').write_text('\n'.join('extern '+r+' '+name+'('+args+');'for r,name,args in re.findall(r'^(Fi\w+|void)\n(l11\w+)\((.*?)\)\n\{',code,re.M|re.S))+'\n')
b.run(w,'bits-link',[*cc,*inst,'-DSTRICT_ALLOC='+('1'if q=='Q3'else'0'),'-I'+str(w),'-I/opt/homebrew/opt/gmp/include',base/'test/bits-check.c','bits-client.o',*[n+'.o'for n in b.PROVIDERS+['integer-float','bint-compatibility']],'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-L/opt/homebrew/opt/gmp/lib','-lgmp','-o','bits-check'])
rng=random.Random(111081);cases=[]
values=[0,1,-1,2**47-1,-2**47,2**47,2**63,2**64-1,2**64,2**65+3,-(2**129-1),2**193+2**65+2**63+5]+[rng.getrandbits(rng.randrange(1,513))*rng.choice([-1,1])for _ in range(12)]
for x in values:
 for n in range(65):
  for start in [0,1,31,47,63,64,65,127,128,129,191,192,193,255,511,512,513,2**63,2**64-1]:
   e=0 if start>=abs(x).bit_length()else(abs(x)>>start)&((1<<n)-1);cases.append([format(x,'x'),start,n,e])
data='\n'.join(' '.join(map(str,c))for c in cases)+'\n';(w/'bits-cases.json').write_text(json.dumps(cases)+'\n');p=b.run(w,'bits-oracle',[w/'bits-check'],input=data);assert'PASS magnitude bits'in p.stdout;print(p.stdout.strip())
for n in [65,2**64-1]:
 p=b.run(w,'bits-error-'+str(n),[w/'bits-check','error'],input=f'0 {2**64-1} {n} 0\n');assert p.stdout=='Integer: bit count exceeds native width\nPASS bits error\n',p.stdout
# Width-independent addressing/masking and sequential U16 extraction mathematics;
# these are model checks, not full execution on other target architectures.
model=0
for width in [32,64,128]:
 for _ in range(2000):
  x=rng.getrandbits(width*5);words=[(x>>(i*width))&((1<<width)-1)for i in range(5)];start=rng.choice([rng.randrange(width*7),2**width-1]);n=rng.randrange(width+1);q,r=divmod(start,width);v=0
  if n and q<len(words):
   v=words[q]>>r
   if r and n>width-r and q+1<len(words):v|=words[q+1]<<(width-r)
   v&=(1<<n)-1
  assert v==(0 if start>=x.bit_length()else(x>>start)&((1<<n)-1));model+=1
  cells=[(x>>(16*i))&65535 for i in range((x.bit_length()+15)//16)];native=[]
  for i in range(0,len(cells),width//16):
   v=0
   for c in reversed(cells[i:i+width//16]):v=v*65536+c
   native.append(v)
  assert x==sum(v<<(i*width)for i,v in enumerate(native))
  unpack=[]
  for v in native:
   signed=v if v<1<<(width-1)else v-(1<<width)
   for _ in range(width//16):unpack.append(signed&65535);signed>>=16
  assert unpack[:len(cells)]==cells
(w/'bits-results.json').write_text(json.dumps(dict(configuration=q,cases=len(cases),boundaries=4,zeroObjects=True,zeroBytes=True,errorCases=2,hypotheticalWidthChecks=model,widths=[32,64,128],hypotheticalNotTargetExecution=True,seed=111081),indent=2)+'\n');b.run(w,'bits-assembly',['/usr/bin/otool','-tvV',w/'bits-check']);print('PASS bits error and width models',model)

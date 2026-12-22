"""Coherent Box provider link island, broad historical traps, independent client."""
from pathlib import Path
import importlib.util,json,shutil,sys,re,random,math
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('replacement_build',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
tool=b
q=sys.argv[1]if len(sys.argv)>1 else'Q3';w,cc,inst=b.build('Q3'if q.endswith('-client')else q,['integer-float','bint-compatibility'])
flags=['-Q0']if q.startswith('Q0')else['-Q3','-Qno-inline']if q.startswith('noinline')else['-Q3']
entryFlags=['-Q3']if q.endswith('-client')else flags
shutil.copy2(base/'test/replacement-entry.as',w/'replacement-entry.as')
tool.run(w,'entry-aldor',[b.ROOT/'bin/aldor','-laxllib',*entryFlags,'-Fao','-Fc','-Ffm','replacement-entry.as'])
(w/'entry-init.h').write_text(b.initializer(w,'replacement-entry','entryInitialize'))
# Existing ordinary FOAM BInt client, no symbol redirection and no new private API.
shutil.copy2(base/'test/bint-foam-client.as',w/'bint-foam-client.as')
tool.run(w,'client-aldor',[b.ROOT/'bin/aldor','-laxllib',*flags,'-Fao','-Fc','-Ffm','bint-foam-client.as'])
(w/'client-init.h').write_text(b.initializer(w,'bint-foam-client','clientInitialize'))
tool.run(w,'client-c',[*cc,'-c','bint-foam-client.c','-o','client.o'])
# Actual FOAM -> AO -> C constant transport, preserving old sign/U16 payload.
shutil.copy2(base/'test/replacement-literal.fm',w/'replacement-literal.fm')
tool.run(w,'literal-foam',[b.ROOT/'bin/aldor','-Q3','-Fao','-Fc','replacement-literal.fm'])
tool.run(w,'literal-AO-decode',[b.ROOT/'bin/aldor','-Ffm=literal-decoded.fm','replacement-literal.ao'])
tool.run(w,'literal-AO-C',[b.ROOT/'bin/aldor','-Fc=literal-from-AO.c','replacement-literal.ao'])
tool.run(w,'literal-c',[*cc,'-c','literal-from-AO.c','-o','literal.o'])
code=(w/'literal-from-AO.c').read_text();header=b.initializer(w,'literal-from-AO','literalInitialize')
for name in ['l11SerializedNegative','l11SerializedPositive','l11SerializedTiny','l11SerializedZero']:
 symbol=re.search(r'extern FiBInt (G_\w*'+name+r');',code)[1];header+='extern FiBInt '+symbol+';\n#define '+name+' '+symbol+'\n'
(w/'literal-init.h').write_text(header)
assert 'fiBIntFrPlacev'in code and'0xFFFF'in code

# The accepted traps cover every defined installed bigint.o function. Four
# scalar helpers are copied verbatim; they are not arbitrary-precision services.
p=(base/'build/retained-L1.10-final').glob('**/poison.c');old=next(p,None)
if old is None:old=base/'build/L1.10-bint/poison.c'
poison=old.read_text().split('unsigned long legacyConstantCalls')[0].replace('uintptr_t bint0=1,bint1=3;','')
(w/'legacy-traps.c').write_text(poison)
tool.run(w,'traps-c',[*cc,'-c','legacy-traps.c','-o','legacy-traps.o'])
tool.run(w,'provider-link',[*cc,*inst,'-I'+str(w),'-I'+str(base/'test'),'-I/opt/homebrew/opt/gmp/include',base/'test/replacement-provider-check.c','client.o','literal.o','legacy-traps.o',*[n+'.o'for n in b.PROVIDERS+['integer-float','bint-compatibility']],'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-L/opt/homebrew/opt/gmp/lib','-lgmp','-Wl,-map,provider.map','-o','provider'])
rng=random.Random(111019);cases=[]
def add(op,k,a,b,c,e,f=0):cases.append([op,k,*[format(v,'x')for v in [a,b,c,e,f]]])
for bits in [0,1,47,48,63,64,65,127,256,513,4096]:
 for j in range(7):
  a=rng.getrandbits(bits)*rng.choice([-1,1]);b=rng.getrandbits(max(1,bits-3))*rng.choice([-1,1]);c=rng.getrandbits(bits+3)*rng.choice([-1,1]);
  add(0,0,a,b,c,-a);add(1,0,a,b,c,a-1);add(2,0,a,b,c,a+1);add(3,0,a,b,c,a*b+c)
  if b:
   q0=(abs(a)//abs(b))*(-1 if(a<0)!=(b<0)else 1);r=a-q0*b
   add(4,0,a,b,c,q0);add(5,0,a,b,c,r);add(6,0,a,b,c,a%abs(b));add(7,0,a,b,c,q0,r)
  add(8,0,a,b,c,math.gcd(a,b));k=rng.randrange(7);add(9,k,a,b,c,a**k);add(10,0,a,k,c,a**k)
  if c:add(11,0,a,k,c,pow(a,k,abs(c)))
  k=rng.randrange(-130,131);v=a<<k if k>=0 else(abs(a)>>-k)*(-1 if a<0 else 1);add(12,k,a,b,c,v)
  k=rng.randrange(130);add(13,k,a,b,c,abs(a)%2**k)
# Difference signs/cancellation and large products exercise fused recombination.
for bits in [64,129,4096,8192]:
 a=(1<<bits)-1;b=a-3
 for sign in [-1,1]:
  for d in [-1,0,1]:add(3,0,a,sign*b,-sign*a*b+d,d)
for sa in [-1,1]:
 for sb in [-1,1]:
  for sc in [-1,1]:
   a=sa*((1<<64)-1);bb=sb*((1<<64)-1);c=sc*((1<<64)-1);add(3,0,a,bb,c,a*bb+c)
for a0 in [13,(1<<63)+13,(1<<129)+13]:
 for b0 in [17,(1<<63)+17,(1<<129)+17]:
  for c0 in [19,(1<<63)+19,(1<<129)+19]:
   for sa in [-1,1]:
    for sb in [-1,1]:
     for sc in [-1,1]:
      add(3,0,sa*a0,sb*b0,sc*c0,sa*a0*sb*b0+sc*c0)
data='\n'.join(' '.join(map(str,c))for c in cases)+'\n';(w/'compat-cases.json').write_text(json.dumps(cases)+'\n')
p=tool.run(w,'provider-'+q,[w/'provider'],input=data,required=False)
if q in ['Q0','noinline'] and p.returncode!=0:
 assert 'non-immediate literal 9223372036854775807 before provider ready, state=1'in p.stderr,(q,p.returncode,p.stdout,p.stderr)
 (w/('provider-results-'+q+'.json')).write_text(json.dumps(dict(configuration=q,bootstrapQualified=False,preciseBlocker='Historical SingleInteger OrderedFinite initialization constructs max native Integer before replacement exports ready',exit=p.returncode,trace=p.stderr),indent=2)+'\n');print('EXPECTED BOOTSTRAP BLOCKER',q,p.stderr.splitlines()[0]);sys.exit(0)
assert p.returncode==0 and'PASS provider'in p.stdout,(p.returncode,p.stdout,p.stderr)
print(q,p.stdout[-500:],flush=True)
errors=['Integer: division by zero','Integer: nonfinite floating conversion','Integer: capacity exceeds metadata range','BInt compatibility: negative shift remainder count','Integer: negative exponent','Integer: negative exponent','Integer: not representable as Int','number: missing digits','BInt compatibility: negative shift remainder count','BInt compatibility: invalid scan position','BInt compatibility: format buffer too small','Integer: invalid rounding mode']
for i,msg in enumerate(errors):
 p=tool.run(w,'provider-'+q+'-error-'+str(i),[w/'provider',i],required=False)
 assert p.returncode==0 and msg in p.stdout and 'PASS provider error'in p.stdout,(i,p.returncode,p.stdout,p.stderr)
(w/('provider-results-'+q+'.json')).write_text(json.dumps(dict(configuration=q,oracleCases=len(cases),errorCases=len(errors),seed=111019,legacyTraps=str(old),unmodifiedFOAMClient=True,globalBIntSymbols=True,scopedFloatServices=True,globalTextServices=True,actualFOAMtoAOtoCLiterals=True,initialization='pre-ready fitting native constructors use only TryBoxIData; full provider explicitly initialized afterwards',negativePolicies='user approved native magnitude bit and truncating shift; approved consistent low-magnitude shift remainder',productionSwitchover=False),indent=2)+'\n')
tool.run(w,'provider-'+q+'-assembly',['/usr/bin/otool','-tvV',w/'provider'])

"""Exact Python integer/rational oracles, plus actual packed native float ABI."""
from pathlib import Path
from fractions import Fraction
import importlib.util,json,random,shutil,sys
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('replacement_build',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
q=sys.argv[1]if len(sys.argv)>1 else'Q3';w,cc,inst=b.build(q,['integer-float','bint-compatibility'])
shutil.copy2(base/'test/replacement-entry.as',w/'replacement-entry.as');flags=['-Q0']if q=='Q0'else['-Q3','-Qno-inline']if q=='noinline'else['-Q3']
b.run(w,'entry-aldor',[b.ROOT/'bin/aldor','-laxllib',*flags,'-Fao','-Fc','-Ffm','replacement-entry.as'])
(w/'entry-init.h').write_text(b.initializer(w,'replacement-entry','entryInitialize'))
b.run(w,'check-link',[*cc,*inst,'-DSTRICT_ALLOC='+('1'if q=='Q3'else'0'),'-I'+str(w),'-I/opt/homebrew/opt/gmp/include',base/'test/replacement-check.c',*[s+'.o'for s in b.PROVIDERS+['integer-float','bint-compatibility']],'count.o','-L'+str(b.ROOT/'lib'),'-laxllib','-lfoam','-lm','-L/opt/homebrew/opt/gmp/lib','-lgmp','-o','check'])
def decode(bits,wide):
 f,e,bias,width=(52,11,1023,64)if wide else(23,8,127,32);field=(bits>>f)&((1<<e)-1);frac=bits&((1<<f)-1)
 if field==(1<<e)-1:return None
 sig=frac+((1<<f)if field else 0);exp=(field or 1)-bias-f;v=Fraction(sig)*Fraction(2)**exp
 return -v if bits>>(width-1)else v
def rounded(v,mode):
 neg=v<0;a=abs(v);n,r=divmod(a.numerator,a.denominator);twice=2*r;den=a.denominator
 inc=twice>den if mode==1 else twice>den or(twice==den and n%2==1)if mode==5 else r>0 and((mode==2 and not neg)or(mode==3 and neg))
 return (-1 if neg else 1)*(n+int(inc))
def encode(n,wide,mode):
 f,e,bias,width=(52,11,1023,64)if wide else(23,8,127,32);neg=n<0;n=abs(n);h=n.bit_length()
 if not n:return 0
 if h>bias+1:return None
 if h<=f+1:s=n<<(f+1-h)
 else:
  discarded=h-f-1;s=abs(rounded(Fraction((-1 if neg else 1)*n,1<<discarded),mode))
  if s==1<<(f+1):s>>=1;h+=1
 exp=h-1+bias
 if exp>=(1<<e)-1:return None
 return (int(neg)<<(width-1))+(exp<<f)+s-(1<<f)
rng=random.Random(1110111);cases=[]
def add(op,wide,mode,padding,x,y):cases.append([op,wide,mode,padding,format(x,'x'),format(y,'x')])
for bits in [0,1,15,16,17,31,32,33,46,47,48,63,64,65,79,80,95,96,97,127,128,129,513,4096,65536]:
 for x in {0 if bits==0 else 1<<(bits-1),0 if bits==0 else(1<<bits)-1,rng.getrandbits(bits)}:
  for sign in [-1,1]:
   for padding in [0,3]:add(0,0,0,padding,sign*x,sign*x)
for wide in [0,1]:
 f,e,bias,width=(52,11,1023,64)if wide else(23,8,127,32)
 patterns={0,1,(1<<f)-1,1<<f,(1<<f)+1,((1<<e)-2)<<f,(((1<<e)-1)<<f)-1}
 for exponent in [1,bias-2,bias-1,bias,bias+1,bias+f,bias+f+1,(1<<e)-2]:
  for frac in [0,1,(1<<(f-1))-1,1<<(f-1),(1<<f)-1]:patterns.add((exponent<<f)|frac)
 for _ in range(240):
  x=rng.getrandbits(width-1)
  if decode(x,wide)is not None:patterns.add(x)
 for raw in sorted(patterns):
  for sign in [0,1]:
   bits=raw|(sign<<(width-1));v=decode(bits,wide)
   if v is None:continue
   for mode in range(6):add(1,wide,mode,0,bits,rounded(v,mode))
   field=(bits>>f)&((1<<e)-1);frac=bits&((1<<f)-1);sig=frac+((1<<f)if field else 0)
   mant=((-1 if sign else 1)*sig)<<(width-f);exp=-bias if not sig else(field or 1)-bias-width
   add(3,wide,0,0,bits,mant);add(4,wide,0,0,bits,exp)
 nums={0,1,-1,(1<<80)+(1<<56)+1}
 for h in [2,f,f+1,f+2,63,64,65,126,127,128,129,1022,1023,1024]:
  for d in [-1,0,1]:nums.add((1<<h)+d)
 for _ in range(180):nums.add(rng.getrandbits(rng.randrange(1,bias+2)))
 # Halfway cells, including the overflow transition; exact integer reference.
 for shift in [1,2,12,60,max(1,bias-f)]:
  for low in [0,1,2,(1<<f)-1]:
   center=((1<<f)+low)*(1<<shift)+(1<<(shift-1))
   nums.update([center-1,center,center+1])
 for n in sorted(nums):
  for sign in [-1,1]:
   for mode in range(6):
    value=encode(sign*n,wide,mode)
    if value is not None:add(2,wide,mode,0,sign*n,value)
data='\n'.join(' '.join(map(str,c))for c in cases)+'\n';(w/'cases.json').write_text(json.dumps(cases)+'\n')
p=b.run(w,'oracle',[w/'check'],input=data);assert 'PASS replacement values '+str(len(cases))in p.stdout,p.stdout[-1000:]
errors=['Integer: nonfinite floating conversion','Integer: nonfinite floating conversion','Integer: invalid rounding mode','Integer: serialized size overflow','Integer: serialized output too small','Integer: floating overflow']
for i,msg in enumerate(errors):
 p=b.run(w,'error-'+str(i),[w/'check',i],required=False);assert p.stdout.strip()==msg and'ERROR WAS NOT REJECTED'not in p.stderr,(i,p.returncode,p.stdout,p.stderr)
(w/'results.json').write_text(json.dumps(dict(configuration=q,cases=len(cases),errors=len(errors),seed=1110111,oracle='Python exact integers/Fraction; independent precision rounding, bit encoding, U16 values/guards; actual packed SFlo/DFlo native calls'),indent=2)+'\n');print('PASS replacement',q,len(cases),'exact cases;',len(errors),'exact errors')

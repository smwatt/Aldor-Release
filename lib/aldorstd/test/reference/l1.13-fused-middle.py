"""Prepare an isolated, generally useful ternary digit-operation experiment."""
from pathlib import Path
import hashlib,json,shutil
base=Path(__file__).resolve().parent.parent;frozen=base/'build/retained-L1.12-final/source/src';out=base/'build/L1.13/fused-middle-source'
if not out.exists():shutil.copytree(frozen,out)
source=(frozen/'digit-arithmetic.as').read_text();body=(base/'bench/l1.13-triple-body.as').read_text()
source=source.replace('+++ Native64 magnitude kernels;',body+'\n+++ Native64 magnitude kernels;',1)
mark=' +++ Add to r: old(r)+x+carryIn=new(r)+carryOut*B^n.';assert source.count(mark)==1
source=source.replace(mark,''' +++ Overwrite all r: x+y+t=new(r)+carryOut*B^n, carryOut in0..2.
 +++ Require length(r)>=each source length. Empty inputs return0.
 +++ Zero extend sources. Exact aliases allowed; partial destination overlap forbidden.
 setAdd!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan)->(carryOut:Digit);
 +++ Overwrite all r: x+y-t=new(r)+high*B^n, high in-1..1.
 +++ Same extents/aliasing as ternary setAdd!. Empty inputs return0.
 setAddSub!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan)->(high:SInt);
'''+mark,1)
mark=' SingleAddSub(add!,Chain64__AddStep);';assert source.count(mark)==1
source=source.replace(mark,''' SetTriple(setAdd!,Chain64__AddStep,Digit,digit(((carry1 pretend SNat)+(carry2 pretend SNat))pretend Bits));
 SetTriple(setAddSub!,Chain64__SubStep,SInt,(carry1 pretend SInt)-(carry2 pretend SInt));
'''+mark,1)
(out/'digit-arithmetic.as').write_text(source)
s=(frozen/'karatsuba-core.as').read_text()
old='''    -- Fixed-width modular intermediate may be negative: retain its borrow.
    borrow:=setSub!(mid,z0,coerce(mid),0@Digit);
    carry:=add!(mid,z2,0@Digit);
    if carry~=borrow then error "Karatsuba: middle borrow/carry mismatch";'''
assert s.count(old)==1;s=s.replace(old,'''    high:=setAddSub!(mid,z0,z2,coerce mid);
    if high~=0@SInt then error "Karatsuba: middle borrow/carry mismatch";''')
old='''    carry:=add!(mid,z0,0@Digit);carry2:=add!(mid,z2,0@Digit);
    if carry~=0@Digit or carry2~=0@Digit then error "Karatsuba: middle overflow";'''
assert s.count(old)==1;s=s.replace(old,'''    carry:=setAdd!(mid,z0,z2,coerce mid);
    if carry~=0@Digit then error "Karatsuba: middle overflow";''')
(out/'karatsuba-core.as').write_text(s)
(out/'experiment-manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.glob('*.as'))},indent=2)+'\n')
print('PASS isolated ternary arithmetic/middle source prepared; live src unchanged')

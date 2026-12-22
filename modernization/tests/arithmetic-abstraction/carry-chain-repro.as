-- Minimal carry-only reproducer; require all spans have at least four digits.
#include "axllib"
#include "aldorstd-internal/storage.as"
import from Index,Digit,Nat,Int,SingleInteger,DigitSpan,DigitSpanRW;
inline from Index,Digit,Nat,Int,DigitSpan,DigitSpanRW;
CBits ==> Bits64$MachineNew;
import {Chain64__AddStep:(CBits,CBits,CBits)->(CBits,CBits);} from Builtin;
local at(i:Index,n:SingleInteger):Index==i+(n pretend Int);
local bits(d:Digit):CBits==coerce(d)$Digit pretend CBits;
export {carryFour:(DigitSpanRW,DigitSpan,DigitSpan)->Digit;} to Foreign C;
carryFour(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):Digit=={
 rs:=start r;xs:=start x;ys:=start y;
 (v0,c0):=Chain64__AddStep(0@SingleInteger pretend CBits,bits elt(x,xs),bits elt(y,ys));
 (v1,c1):=Chain64__AddStep(c0,bits elt(x,at(xs,1)),bits elt(y,at(ys,1)));
 (v2,c2):=Chain64__AddStep(c1,bits elt(x,at(xs,2)),bits elt(y,at(ys,2)));
 (v3,c3):=Chain64__AddStep(c2,bits elt(x,at(xs,3)),bits elt(y,at(ys,3)));
 set!(r,rs,coerce(v0 pretend Nat)$Digit);set!(r,at(rs,1),coerce(v1 pretend Nat)$Digit);
 set!(r,at(rs,2),coerce(v2 pretend Nat)$Digit);set!(r,at(rs,3),coerce(v3 pretend Nat)$Digit);
 coerce(c3 pretend Nat)$Digit;
}

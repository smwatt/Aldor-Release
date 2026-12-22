-- Four-product row block: product carry chain, then destination carry chain.
-- All maps/storage are the existing native Digit/Index/span interfaces.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library DA "digit-arithmetic.ao"
#library AL "arithmetic-algorithms.ao"
import from DA,AL;
FourBits ==> Bits64$MachineNew;
MaskedFourDigitRow: MultiplyAlgorithm == add {
 import from SNat,SInt,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 inline from SNat,SInt,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 import {
  Bits64__And:(FourBits,FourBits)->FourBits;
  Chain64__MulLoHI:(FourBits,FourBits)->(FourBits,FourBits);
  Chain64__AddStep:(FourBits,FourBits,FourBits)->(FourBits,FourBits);
  Chain64__MulAdd:(FourBits,FourBits,FourBits,FourBits)->(FourBits,FourBits);
  SizeOfWord:()->SingleInteger;
 } from Builtin;
 if SizeOfWord()~=8 then error "experiment: native64 required";
 one ==> (1@SingleInteger pretend FourBits);
 z ==> (0@SingleInteger pretend FourBits);
 four ==> (4@SingleInteger pretend SNat);
 local bits(d:Digit):FourBits==coerce(d)$Digit pretend FourBits;
 local digit(d:FourBits):Digit==coerce(d pretend SNat)$Digit;
 local at(i:Index,n:SNat):Index==i+(n pretend SInt);
 local rows!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,aug:Boolean):Digit=={
  nx:=length x;ny:=length y;nr:=length r;
  if nx>nr or ny>nr-nx then error "four-row: insufficient result";
  if not aug then {p:=start r;while p<limit r repeat {set!(r,p,0@Digit);p:=next p;}}
  ix:=start x;row:=start r;overflow:Digit:=0;
  while ix<limit x repeat {
   a:=bits elt(x,ix);iy:=start y;rr:=row;left:=ny;carry:FourBits:=z;
   while left>=four repeat {
    (l0,h0):=Chain64__MulLoHI(a,bits elt(y,iy));
    (l1,h1):=Chain64__MulLoHI(a,bits elt(y,next iy));
    (l2,h2):=Chain64__MulLoHI(a,bits elt(y,at(iy,1@SNat+1)));
    (l3,h3):=Chain64__MulLoHI(a,bits elt(y,at(iy,four-1)));
    -- Assemble d*(four source digits)+the full incoming carry.
    (s0,c0):=Chain64__AddStep(z,l0,carry);
    c0:=Bits64__And(c0,one); -- proven bit; expose its range to native lowering
    (s1,c1):=Chain64__AddStep(c0,l1,h0);
    c1:=Bits64__And(c1,one); -- proven bit; expose its range to native lowering
    (s2,c2):=Chain64__AddStep(c1,l2,h1);
    c2:=Bits64__And(c2,one); -- proven bit; expose its range to native lowering
    (s3,c3):=Chain64__AddStep(c2,l3,h2);
    c3:=Bits64__And(c3,one); -- proven bit; expose its range to native lowering
    top:FourBits:=((h3 pretend SNat)+(c3 pretend SNat)) pretend FourBits;
    -- Add the four old destination digits, with a second carry chain.
    (t0,d0):=Chain64__AddStep(z,s0,bits elt(r,rr));
    d0:=Bits64__And(d0,one); -- proven bit; expose its range to native lowering
    (t1,d1):=Chain64__AddStep(d0,s1,bits elt(r,next rr));
    d1:=Bits64__And(d1,one); -- proven bit; expose its range to native lowering
    (t2,d2):=Chain64__AddStep(d1,s2,bits elt(r,at(rr,1@SNat+1)));
    d2:=Bits64__And(d2,one); -- proven bit; expose its range to native lowering
    (t3,d3):=Chain64__AddStep(d2,s3,bits elt(r,at(rr,four-1)));
    d3:=Bits64__And(d3,one); -- proven bit; expose its range to native lowering
    carry:=((top pretend SNat)+(d3 pretend SNat)) pretend FourBits;
    set!(r,rr,digit t0);set!(r,next rr,digit t1);
    set!(r,at(rr,1@SNat+1),digit t2);set!(r,at(rr,four-1),digit t3);
    iy:=at(iy,four);rr:=at(rr,four);left:=left-four;
   }
   while left>0 repeat {
    (lo,hi):=Chain64__MulAdd(carry,bits elt(r,rr),a,bits elt(y,iy));
    set!(r,rr,digit lo);carry:=hi;iy:=next iy;rr:=next rr;left:=left-1;
   }
   if ny~=0 then {
    if aug then {beyond:=add!(subspan(r,rr,limit r),digit carry);if beyond~=0@Digit then overflow:=1;}
    else set!(r,rr,digit carry);
   }
   ix:=next ix;row:=next row;
  }
  overflow;
 }
 workspaceSize(nx:SNat,ny:SNat):SNat==0;
 addMulWorkspaceSize(nx:SNat,ny:SNat):SNat==0;
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={ignore:=rows!(r,x,y,false);}
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit==rows!(r,x,y,true);
 setMul!(r:NewArray(Digit),rs:Index,nr:SNat,x:NewArray(Digit),xs:Index,nx:SNat,y:NewArray(Digit),ys:Index,ny:SNat,w:NewArray(Digit),ws:Index,nw:SNat):()=={
  setMul!(span(r,rs,at(rs,nr))@DigitSpanRW,span(x,xs,at(xs,nx))@DigitSpan,span(y,ys,at(ys,ny))@DigitSpan,span(w,ws,at(ws,nw))@DigitSpanRW);
 }
}

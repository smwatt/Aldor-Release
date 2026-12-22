-- Standalone experiment. Mathematical radix B is the native Digit radix.
-- Chain64 is the current library's supported native binding, checked below.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library DA "digit-arithmetic.ao"
#library CM "classical-multiplication.ao"
import from DA,CM;
NativeBits ==> Bits64$MachineNew;

ExperimentalKernels: with {
 clear!: DigitSpanRW -> ();
 direct!: (DigitSpanRW,DigitSpan,DigitSpan) -> Digit;
 directSet!: (DigitSpanRW,DigitSpan,DigitSpan) -> ();
 directStats!: (DigitSpanRW,DigitSpan,DigitSpan,NewArray(Digit)) -> ();
 comba!: (DigitSpanRW,DigitSpan,DigitSpan,Boolean) -> Digit;
 combaTwo!: (DigitSpanRW,DigitSpan,DigitSpan,Boolean) -> Digit;
 rows!: (DigitSpanRW,DigitSpan,DigitSpan,Boolean) -> Digit;
 rowsTwo!: (DigitSpanRW,DigitSpan,DigitSpan,Boolean) -> Digit;
} == add {
 import from SNat,SInt,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 inline from SNat,SInt,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 import {
  Chain64__MulLoHI: (NativeBits,NativeBits)->(NativeBits,NativeBits);
  Chain64__AddStep: (NativeBits,NativeBits,NativeBits)->(NativeBits,NativeBits);
  Chain64__MulAdd: (NativeBits,NativeBits,NativeBits,NativeBits)->(NativeBits,NativeBits);
  SizeOfWord: ()->SingleInteger;
 } from Builtin;
 if SizeOfWord() ~= 8 then error "experiment: existing DigitArithmetic requires native64";
 z ==> (0@SingleInteger pretend NativeBits);
 one ==> (1@SingleInteger pretend NativeBits);
 local bits(d:Digit):NativeBits == coerce(d)$Digit pretend NativeBits;
 local digit(d:NativeBits):Digit == coerce(d pretend SNat)$Digit;
 local at(i:Index,n:SNat):Index == i+(n pretend SInt);
 local check(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):() == {
  if length(x)>length(r) or length(y)>length(r)-length(x) then error "experiment: insufficient result";
 }
 clear!(r:DigitSpanRW):() == {
  p:=start r;while p<limit r repeat {set!(r,p,0@Digit);p:=next p;}
 }
 -- Direct accumulation is modulo B^length(r), with one overflow bit returned.
 -- Its overwrite caller clears r. Inputs and destination must be disjoint.
 direct!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):Digit == {
  check(r,x,y);
  if length(x)>length(y) then return direct!(r,y,x);
  ix:=start x;row:=start r;overflow:Digit:=0;
  while ix<limit x repeat {
   a:=bits elt(x,ix);iy:=start y;rr:=row;
   while iy<limit y repeat {
    (lo,hi):=Chain64__MulLoHI(a,bits elt(y,iy));
    (v,c):=Chain64__AddStep(z,bits elt(r,rr),lo);
    set!(r,rr,digit v);
    -- hi <= B-2, hence hi+c <= B-1: no high-digit overflow.
    high:NativeBits:=((hi pretend SNat)+(c pretend SNat)) pretend NativeBits;
    p:=next rr;
    (v2,c2):=Chain64__AddStep(z,bits elt(r,p),high);
    set!(r,p,digit v2);
    if (c2 pretend SNat)~=0@SNat then {
     p:=next p;
     while p<limit r repeat {
      (v3,c3):=Chain64__AddStep(z,bits elt(r,p),one);
      set!(r,p,digit v3);
      if (c3 pretend SNat)=0@SNat then break;
      p:=next p;
     }
     if p=limit r then overflow:=1;
    }
    iy:=next iy;rr:=next rr;
   }
   ix:=next ix;row:=next row;
  }
  overflow;
 }
 directSet!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):() == {
  clear! r;ignore:=direct!(r,x,y);
 }
 -- Untimed instrumentation. Histogram[0]=PP count, [1]=low-add carries,
 -- [2]=propagation entries, [3+L]=entries touching L later cells.
 directStats!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,h:NewArray(Digit)):() == {
  check(r,x,y);clear! r;
  if length(x)>length(y) then {directStats!(r,y,x,h);return;}
  ix:=start x;row:=start r;
  while ix<limit x repeat {
   a:=bits elt(x,ix);iy:=start y;rr:=row;
   while iy<limit y repeat {
    (lo,hi):=Chain64__MulLoHI(a,bits elt(y,iy));
    (v,c):=Chain64__AddStep(z,bits elt(r,rr),lo);set!(r,rr,digit v);
    set!(h,0@Index,coerce(coerce(elt(h,0@Index))$Digit+1)$Digit);
    set!(h,1@Index,coerce(coerce(elt(h,1@Index))$Digit+(c pretend SNat))$Digit);
    high:NativeBits:=((hi pretend SNat)+(c pretend SNat)) pretend NativeBits;
    p:=next rr;(v2,c2):=Chain64__AddStep(z,bits elt(r,p),high);set!(r,p,digit v2);
    if (c2 pretend SNat)~=0@SNat then {
     set!(h,at(1@Index,1@SNat),coerce(coerce(elt(h,at(1@Index,1@SNat)))$Digit+1)$Digit);
     p:=next p;steps:SNat:=0;
     while p<limit r repeat {
      steps:=steps+1;
      (v3,c3):=Chain64__AddStep(z,bits elt(r,p),one);set!(r,p,digit v3);
      if (c3 pretend SNat)=0@SNat then break;
      p:=next p;
     }
     if p=limit r then error "experiment: overwrite carry escaped";
     bin:=at(1@Index,steps+1+1);set!(h,bin,coerce(coerce(elt(h,bin))$Digit+1)$Digit);
    }
    iy:=next iy;rr:=next rr;
   }
   ix:=next ix;row:=next row;
  }
 }

 -- Three native digits; column length <= B is sufficient for the proof.
 -- Actual addressable spans are much shorter. No destination zeroing needed.
 comba!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  check(r,x,y);
  nx:=length x;ny:=length y;nr:=length r;
  a0:NativeBits:=z;a1:NativeBits:=z;a2:NativeBits:=z;k:SNat:=0;
  while k<nr repeat {
   if augment? then {
    (s,c):=Chain64__AddStep(z,a0,bits elt(r,at(start r,k)));a0:=s;
    (s1,c1):=Chain64__AddStep(c,a1,z);a1:=s1;
    a2:=((a2 pretend SNat)+(c1 pretend SNat)) pretend NativeBits;
   }
   first:SNat:=if k<ny then 0 else k-ny+1;
   last:SNat:=min(nx,k+1);
   if first<last then {
    ix:=at(start x,first);iy:=at(start y,k-first);end:=at(start x,last);
    while ix<end repeat {
     (lo,hi):=Chain64__MulLoHI(bits elt(x,ix),bits elt(y,iy));
     (t,c2):=Chain64__AddStep(z,a0,lo);a0:=t;
     (t1,c3):=Chain64__AddStep(c2,a1,hi);a1:=t1;
     a2:=((a2 pretend SNat)+(c3 pretend SNat)) pretend NativeBits;
     ix:=next ix;iy:=prev iy;
    }
   }
   set!(r,at(start r,k),digit a0);a0:=a1;a1:=a2;a2:=z;k:=k+1;
  }
  digit a0;
 }

 -- Initially identical bodies; run.py expands only the simple two-way loops.
 combaTwo!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  check(r,x,y);
  nx:=length x;ny:=length y;nr:=length r;
  a0:NativeBits:=z;a1:NativeBits:=z;a2:NativeBits:=z;k:SNat:=0;
  while k<nr repeat {
   if augment? then {
    (s,c):=Chain64__AddStep(z,a0,bits elt(r,at(start r,k)));a0:=s;
    (s1,c1):=Chain64__AddStep(c,a1,z);a1:=s1;
    a2:=((a2 pretend SNat)+(c1 pretend SNat)) pretend NativeBits;
   }
   first:SNat:=if k<ny then 0 else k-ny+1;
   last:SNat:=min(nx,k+1);
   if first<last then {
    ix:=at(start x,first);iy:=at(start y,k-first);end:=at(start x,last);
    -- COMBA_TWO_LOOP
    while ix<end repeat {
     (lo,hi):=Chain64__MulLoHI(bits elt(x,ix),bits elt(y,iy));
     (t,c2):=Chain64__AddStep(z,a0,lo);a0:=t;
     (t1,c3):=Chain64__AddStep(c2,a1,hi);a1:=t1;
     a2:=((a2 pretend SNat)+(c3 pretend SNat)) pretend NativeBits;
     ix:=next ix;iy:=prev iy;
    }
   }
   set!(r,at(start r,k),digit a0);a0:=a1;a1:=a2;a2:=z;k:=k+1;
  }
  digit a0;
 }

 rows!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  check(r,x,y);
  if length(x)>length(y) then return rows!(r,y,x,augment?);
  if not augment? then clear! r;
  ix:=start x;row:=start r;overflow:Digit:=0;
  while ix<limit x repeat {
   a:=bits elt(x,ix);iy:=start y;rr:=row;carry:NativeBits:=z;
   while iy<limit y repeat {
    (lo,hi):=Chain64__MulAdd(carry,bits elt(r,rr),a,bits elt(y,iy));
    set!(r,rr,digit lo);carry:=hi;rr:=next rr;iy:=next iy;
   }
   if length(y)~=0 then {
    if augment? then {
     beyond:=add!(subspan(r,rr,limit r),digit carry);
     if beyond~=0@Digit then overflow:=1;
    }
    else set!(r,rr,digit carry);
   }
   ix:=next ix;row:=next row;
  }
  overflow;
 }
 rowsTwo!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  check(r,x,y);
  if length(x)>length(y) then return rowsTwo!(r,y,x,augment?);
  if not augment? then clear! r;
  ix:=start x;row:=start r;overflow:Digit:=0;
  while ix<limit x repeat {
   a:=bits elt(x,ix);iy:=start y;rr:=row;carry:NativeBits:=z;
   -- ROW_TWO_LOOP
   while iy<limit y repeat {
    (lo,hi):=Chain64__MulAdd(carry,bits elt(r,rr),a,bits elt(y,iy));
    set!(r,rr,digit lo);carry:=hi;rr:=next rr;iy:=next iy;
   }
   if length(y)~=0 then {
    if augment? then {
     beyond:=add!(subspan(r,rr,limit r),digit carry);
     if beyond~=0@Digit then overflow:=1;
    }
    else set!(r,rr,digit carry);
   }
   ix:=next ix;row:=next row;
  }
  overflow;
 }
}

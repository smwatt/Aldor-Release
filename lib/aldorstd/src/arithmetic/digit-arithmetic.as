---- digit-arithmetic.as: Native64 digit kernels, adapted from MiniBigInt and
---- bigint-v2p at 89ea1b04.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Native64 digit kernels, adapted from MiniBigInt and bigint-v2p at 89ea1b04.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
Bits ==> Bits64$MachineNew;
Count ==> Nat64$MachineNew;
Bit ==> Bits1$MachineNew;

-- Source sharing for the two elementary carry/borrow algorithms.
SetAddSub(NAME,STEP) ==> {
 NAME(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,c:Digit):Digit == {
  if length(r)<length(x) or length(r)<length(y) then error "digit: insufficient extent";
  ir:=start r; ix:=start x; iy:=start y; carry:Bit:=Bits64__Trunc1(word c);
  n:Nat:=min(length(x),length(y)); j:Nat:=0;
  while j<n repeat {
   (lo,hi):=STEP(carry,bits elt(x,at(ix,j)),bits elt(y,at(iy,j)));
   set!(r,at(ir,j),digit lo); carry:=hi; j:=j+1;
  }
  ir:=at(ir,n); ix:=at(ix,n); iy:=at(iy,n);
  while ix<limit x repeat {
   (lo,hi):=STEP(carry,bits elt(x,ix),z);
   set!(r,ir,digit lo); carry:=hi; ir:=next ir; ix:=next ix;
  }
  while iy<limit y repeat {
   (lo,hi):=STEP(carry,z,bits elt(y,iy));
   set!(r,ir,digit lo); carry:=hi; ir:=next ir; iy:=next iy;
  }
  while ir<limit r repeat {
   (lo,hi):=STEP(carry,z,z);
   set!(r,ir,digit lo); carry:=hi; ir:=next ir;
  }
  digit wide carry;
 }
}
IntoAddSub(NAME,STEP,TAIL) ==> {
 NAME(r:DigitSpanRW,x:DigitSpan,c:Digit):Digit == {
  if length(r)<length(x) then error "digit: insufficient extent";
  ir:=start r; ix:=start x; carry:Bit:=Bits64__Trunc1(word c);
  while ix<limit x repeat {
   (lo,hi):=STEP(carry,bits elt(r,ir),bits elt(x,ix));
   set!(r,ir,digit lo); carry:=hi; ir:=next ir; ix:=next ix;
  }
  if ir=limit r then return digit wide carry;
  TAIL(subspan(r,ir,limit r),digit wide carry);
 }
}
-- Fresh destinations need one read/write pass, without copying then updating.
SetSingleAddSub(NAME,STEP) ==> {
 NAME(r:DigitSpanRW,x:DigitSpan,d:Digit):Digit == {
  nr:=length r;nx:=length x;
  if nr<nx then error "digit: insufficient extent";
  ir:=start r;ix:=start x;j:Nat:=0;carry:=word d;
  while j<nx repeat {
   (lo,hi):=STEP(zbit,bits elt(x,at(ix,j)),carry);
   set!(r,at(ir,j),digit lo);carry:=wide hi;j:=j+1;
  }
  while j<nr repeat {
   (lo,hi):=STEP(zbit,z,carry);
   set!(r,at(ir,j),digit lo);carry:=wide hi;j:=j+1;
  }
  digit carry;
 }
}
SingleAddSub(NAME,STEP) ==> {
 NAME(r:DigitSpanRW,d:Digit):Digit == {
  i:=start r; carry:=word d;
  while i<limit r and nonzero? carry repeat {
   (lo,hi):=STEP(zbit,bits elt(r,i),carry);
   set!(r,i,digit lo); carry:=wide hi; i:=next i;
  }
  digit carry;
 }
}

-- Shared one-pass ternary arithmetic. Each chain transports one proved bit.
-- After j digits: low(x+y +/- z)=low(r) and the high correction is
-- (carry1 +/- carry2)*B^j. Read all three current digits before any store.
SetTriple(NAME,STEP,TYPE,RESULT) ==> {
 NAME(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan):TYPE=={
  nr:=length r;nx:=length x;ny:=length y;nt:=length t;
  if nr<nx or nr<ny or nr<nt then error "digit: insufficient extent";
  rs:=start r;xs:=start x;ys:=start y;ts:=start t;
  common:=min(nx,min(ny,nt));j:Nat:=0;carry1:Bit:=zbit;carry2:Bit:=zbit;
  while j<common repeat {
   a:=bits elt(x,at(xs,j));b:=bits elt(y,at(ys,j));c:=bits elt(t,at(ts,j));
   (sum,c1):=Bits64__AddCarry(carry1,a,b);carry1:=c1;
   (value,c2):=STEP(carry2,sum,c);carry2:=c2;
   set!(r,at(rs,j),digit value);j:=j+1;
  }
  while j<nr repeat {
   a:=if j<nx then bits elt(x,at(xs,j))else z;
   b:=if j<ny then bits elt(y,at(ys,j))else z;
   c:=if j<nt then bits elt(t,at(ts,j))else z;
   (sum,c1):=Bits64__AddCarry(carry1,a,b);carry1:=c1;
   (value,c2):=STEP(carry2,sum,c);carry2:=c2;
   set!(r,at(rs,j),digit value);j:=j+1;
  }
  RESULT;
 }
}

+++ Native64 magnitude kernels; B=2^64, n=length(r), low digit at start.
+++ Sources are initialized, read-only and significance aligned.
+++ Non-set operations require initialized r. Set operations overwrite all r.
+++ Exact whole-region aliases are allowed; partial destination overlap is not.
+++ Read-only operands may overlap. No optimized kernel allocates storage.
DigitArithmetic: with {
 +++ Count significant digits, ignoring high zeros. Empty and zero return zero.
 significantDigits: (x:DigitSpan) -> (used:Nat);
 +++ Return significant bit count, or zero for zero. Require the result fits Nat.
 bitLength: (x:DigitSpan) -> (bits:Nat);
 +++ Compare unsigned magnitudes, ignoring high zeros; return -1, 0 or 1.
 compare: (x:DigitSpan,y:DigitSpan) -> (order:Int);
 +++ Return count magnitude bits starting at bit first, zero extended. count
 +++ may be0 through W=8*SizeOfWord(); error "Integer: bit count exceeds native width"
 +++ otherwise. Never form first+count. Read at most two initialized native
 +++ digits; accept empty/high-zero spans and arbitrary absolute starts.
 +++ Preserve x; allocate no storage in optimized code.
 bits:(x:DigitSpan,first:Nat,count:Nat)->(value:Nat);
 +++ Extract position in radix 2^width from the least significant end.
 +++ position is relative, unlike elt indices. Require 1<=width<=64.
 +++ Zero-extend beyond the magnitude; support cross-digit extraction.
 radixDigit: (x:DigitSpan,position:Index,width:Nat) -> (value:Digit);
 +++ Overwrite r: x+y+carryIn=new(r)+carryOut*B^n.
 +++ Require length(r)>=length(x),length(y), and carryIn in 0..1.
 +++ Empty inputs return carryIn. Nonempty carryOut is 0 or 1.
 setAdd!: (r:DigitSpanRW,x:DigitSpan,y:DigitSpan,carryIn:Digit) -> (carryOut:Digit);
 +++ Overwrite r: x-y-borrowIn=new(r)-borrowOut*B^n.
 +++ Require length(r)>=length(x),length(y), and borrowIn in 0..1.
 +++ Empty inputs return borrowIn. Nonempty borrowOut is 0 or 1.
 setSub!: (r:DigitSpanRW,x:DigitSpan,y:DigitSpan,borrowIn:Digit) -> (borrowOut:Digit);
 +++ Overwrite all r: x+y+t=new(r)+carryOut*B^n, carryOut in0..2.
 +++ Require length(r)>=each source length. Empty inputs return0.
 +++ Zero extend sources. Exact aliases allowed; partial destination overlap forbidden.
 setAdd!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan)->(carryOut:Digit);
 +++ Overwrite all r: x+y-t=new(r)+high*B^n, high in-1..1.
 +++ Same extents/aliasing as ternary setAdd!. Empty inputs return0.
 setAddSub!:(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,t:DigitSpan)->(high:Int);
 +++ Add to r: old(r)+x+carryIn=new(r)+carryOut*B^n.
 +++ Require length(r)>=length(x), carryIn in 0..1.
 +++ Empty inputs return carryIn; nonempty carryOut is 0 or 1.
 add!: (r:DigitSpanRW,x:DigitSpan,carryIn:Digit) -> (carryOut:Digit);
 +++ Subtract from r: old(r)-x-borrowIn=new(r)-borrowOut*B^n.
 +++ Require length(r)>=length(x), borrowIn in 0..1.
 +++ Empty inputs return borrowIn; nonempty borrowOut is 0 or 1.
 sub!: (r:DigitSpanRW,x:DigitSpan,borrowIn:Digit) -> (borrowOut:Digit);
 +++ Add a full digit: old(r)+value=new(r)+carryOut*B^n.
 +++ Empty r returns value; nonempty carryOut is 0 or 1.
 add!: (r:DigitSpanRW,value:Digit) -> (carryOut:Digit);
 +++ Subtract a full digit: old(r)-value=new(r)-borrowOut*B^n.
 +++ Empty r returns value; nonempty borrowOut is 0 or 1.
 sub!: (r:DigitSpanRW,value:Digit) -> (borrowOut:Digit);
 +++ Overwrite every destination digit: x+value=new(r)+carryOut*B^n,
 +++ or x-value=new(r)-borrowOut*B^n. Require length(r)>=length(x).
 +++ Exact aliases are allowed; partial destination overlap is not.
 +++ Empty r/x returns value. Nonempty outputs return a carry/borrow bit.
 setAdd!: (r:DigitSpanRW,x:DigitSpan,value:Digit) -> (carryOut:Digit);
 setSub!: (r:DigitSpanRW,x:DigitSpan,value:Digit) -> (borrowOut:Digit);
 +++ Multiply in place: old(r)*multiplier+carryIn=new(r)+carryOut*B^n.
 +++ Carries are full digits. Empty r returns carryIn.
 mul!: (r:DigitSpanRW,multiplier:Digit,carryIn:Digit) -> (carryOut:Digit);
 +++ Divide in place: remainderIn*B^n+old(r)=divisor*new(r)+remainderOut.
 +++ Require divisor>0 and remainderIn<divisor. Ensure remainderOut<divisor.
 +++ Traverse high to low; empty r returns remainderIn.
 div!: (r:DigitSpanRW,divisor:Digit,remainderIn:Digit) -> (remainderOut:Digit);
 +++ Overwrite r: x*multiplier+carryIn=new(r)+carryOut*B^n.
 +++ Require length(r)>=length(x). Carries are full digits.
 +++ Empty r/x returns carryIn; missing high source digits are zero.
 setMul!: (r:DigitSpanRW,x:DigitSpan,multiplier:Digit,carryIn:Digit) -> (carryOut:Digit);
 +++ Accumulate: old(r)+x*multiplier+carryIn=new(r)+carryOut*B^n.
 +++ Require length(r)>=length(x). Carries are full digits. Empty returns carryIn.
 addMul!: (r:DigitSpanRW,x:DigitSpan,multiplier:Digit,carryIn:Digit) -> (carryOut:Digit);
 +++ Subtract product: old(r)-x*multiplier-borrowIn=new(r)-borrowOut*B^n.
 +++ Require length(r)>=length(x). Borrows are full digits. Empty returns borrowIn.
 subMul!: (r:DigitSpanRW,x:DigitSpan,multiplier:Digit,borrowIn:Digit) -> (borrowOut:Digit);
 +++ Shift in place: old(r)*2^count+fragmentIn=new(r)+fragmentOut*B^n.
 +++ Require 0<=count<64, fragmentIn<2^count. Fragments are right aligned.
 +++ Count zero requires fragment zero, changes nothing, returns zero.
 +++ Empty r returns fragmentIn.
 shiftUp!: (r:DigitSpanRW,count:Nat,fragmentIn:Digit) -> (fragmentOut:Digit);
 +++ Shift in place: old(r)+fragmentIn*B^n=new(r)*2^count+fragmentOut.
 +++ Require 0<=count<64, fragmentIn<2^count. Fragments are right aligned.
 +++ Count zero requires fragment zero, changes nothing, returns zero.
 +++ Empty r returns fragmentIn.
 shiftDown!: (r:DigitSpanRW,count:Nat,fragmentIn:Digit) -> (fragmentOut:Digit);
 +++ Copy x with zero padding to all r, then shift as above in one pass.
 +++ Require length(r)>=length(x), count<64 and fragmentIn<2^count.
 +++ Count zero requires fragment zero and copies/pads x, returning zero.
 +++ Down's fragment enters at B^length(r), including padded destinations.
 +++ Empty r/x returns fragmentIn. The common alias preconditions apply.
 setShiftUp!: (r:DigitSpanRW,x:DigitSpan,count:Nat,fragmentIn:Digit) -> (fragmentOut:Digit);
 setShiftDown!: (r:DigitSpanRW,x:DigitSpan,count:Nat,fragmentIn:Digit) -> (fragmentOut:Digit);
} == add {
 import from Nat,Int,Index,Digit,DigitSpan,DigitSpanRW,Boolean,SingleInteger;
 inline from Nat,Int,Index,Digit,DigitSpan,DigitSpanRW;
 import {
  Bits64__AddCarry: (Bit,Bits,Bits)->(Bits,Bit);
  Bits64__SubBorrow: (Bit,Bits,Bits)->(Bits,Bit);
  Bits64__Trunc1: Bits->Bit;
  Convert64__ZeroExtend1: Bit->Bits;
  Bits1__Zero: ()->Bit;
  Chain64__MulAdd: (Bits,Bits,Bits,Bits)->(Bits,Bits);
  Chain64__MulSub: (Bits,Bits,Bits,Bits)->(Bits,Bits);
  Chain64__MulLoHI: (Bits,Bits)->(Bits,Bits);
  Chain64__DivStep: (Bits,Bits,Bits)->(Bits,Bits);
  Nat64__Div: (Count,Count)->(Count,Count);
  Bits64__Zero: ()->Bits;
  Bits64__Ones: ()->Bits;
  Bits64__EQ: (Bits,Bits)->Bits1$MachineNew;
  Bits64__NE: (Bits,Bits)->Bits1$MachineNew;
  Bits64__ShL: (Bits,Count)->Bits;
  Bits64__ShR: (Bits,Count)->Bits;
  Bits64__Or: (Bits,Bits)->Bits;
  Bits64__And: (Bits,Bits)->Bits;
  SIntLength: SingleInteger->SingleInteger;
  SizeOfWord: ()->SingleInteger;
  SIntTimes:(SingleInteger,SingleInteger)->SingleInteger;
 } from Builtin;
 -- Chain64 is fixed64, not a target-dependent native-word operation.
 width ==> (64@SingleInteger pretend Nat);
 if SizeOfWord() ~= 8 then error "DigitArithmetic: native64 required";
 z ==> Bits64__Zero();
 zbit ==> Bits1__Zero();
 local wide(c:Bit):Bits == Convert64__ZeroExtend1 c;
 local nonzero?(a:Bits):Boolean == Bits64__NE(a,z) pretend Boolean;
 local word(d:Digit):Bits == coerce(d)$Digit pretend Bits;
 local bits(d:Digit):Bits == word d;
 local digit(b:Bits):Digit == coerce(b pretend Nat)$Digit;
 local at(s:Index,n:Nat):Index == s+(n pretend Int);

 significantDigits(x:DigitSpan):Nat == {
  i:=limit x;
  while i>start x repeat {
   i:=prev i;
   if elt(x,i)~=0@Digit then return coerce(next i)$Index-coerce(start x)$Index;
  }
  0;
 }
 bitLength(x:DigitSpan):Nat == {
  n:=significantDigits x;
  if n=0 then return 0;
  d:Nat:=coerce(elt(x,at(start x,n-1)))$Digit;
  -- SIntLength is the registered FOAM bit-length primitive. Its positive
  -- input range plus an unsigned high-bit test covers all native digit bits.
  h:Nat:=if d>((max$Int)@Int pretend Nat) then width else
          SIntLength(d pretend SingleInteger) pretend Nat;
  if n-1>(max@Nat-h) quo width then error "digit: bit length overflow";
  (n-1)*width+h;
 }
 compare(x:DigitSpan,y:DigitSpan):Int == {
  nx:=significantDigits x; ny:=significantDigits y;
  if nx<ny then return -1; if nx>ny then return 1;
  ix:=at(start x,nx); iy:=at(start y,ny);
  while ix>start x repeat {
   ix:=prev ix; iy:=prev iy; a:=elt(x,ix); b:=elt(y,iy);
   if a<b then return -1; if a>b then return 1;
  }
  0;
 }
 bits(x:DigitSpan,first:Nat,count:Nat):Nat=={
  w:Nat:=SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat;
  if count>w then error "Integer: bit count exceeds native width";
  if count=0 then return 0;
  q:=first quo w;b:=first rem w;n:=length x;
  if q>=n then return 0;
  i:=at(start x,q);value:=word elt(x,i);
  if b~=0 then {
   value:=Bits64__ShR(value,b pretend Count);
   -- A second read is necessary only when the requested fragment crosses
   -- the boundary, and q<n proves q+1 cannot wrap an addressable array size.
   if count>w-b and q+1<n then value:=Bits64__Or(value,Bits64__ShL(word elt(x,next i),(w-b) pretend Count));
  }
  if count<w then value:=Bits64__And(value,Bits64__ShR(max@Nat pretend Bits,(w-count) pretend Count));
  value pretend Nat;
 }
 radixDigit(x:DigitSpan,p:Index,w:Nat):Digit == {
  if w=0 or w>width then error "digit: radix width must be 1..64";
  pos:Nat:=coerce(p)$Index;
  -- q=floor(pos*w/64), b=(pos*w) mod64 without overflowing pos*w.
  small:Nat:=(pos rem width)*w;
  q:Nat:=(pos quo width)*w+small quo width; b:Nat:=small rem width;
  if q>=length x then return 0;
  i:=at(start x,q); a:=bits elt(x,i);
  if b~=0 then {
   a:=Bits64__ShR(a,b pretend Count);
   i:=next i;
   if i<limit x then a:=Bits64__Or(a,Bits64__ShL(bits elt(x,i),(width-b) pretend Count));
  }
  if w<width then a:=Bits64__And(a,Bits64__ShR(Bits64__Ones(),(width-w) pretend Count));
  digit a;
 }
 SetAddSub(setAdd!,Bits64__AddCarry);
 SetAddSub(setSub!,Bits64__SubBorrow);
 SetTriple(setAdd!,Bits64__AddCarry,Digit,digit((((wide carry1) pretend Nat)+((wide carry2) pretend Nat))pretend Bits));
 SetTriple(setAddSub!,Bits64__SubBorrow,Int,((wide carry1) pretend Int)-((wide carry2) pretend Int));
 SetSingleAddSub(setAdd!,Bits64__AddCarry);
 SetSingleAddSub(setSub!,Bits64__SubBorrow);
 SingleAddSub(add!,Bits64__AddCarry);
 SingleAddSub(sub!,Bits64__SubBorrow);
 IntoAddSub(add!,Bits64__AddCarry,add!);
 IntoAddSub(sub!,Bits64__SubBorrow,sub!);

 setMul!(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit == {
  if length(r)<length(x) then error "digit: insufficient extent";
  rs:=start r; xs:=start x; n:=length x; j:Nat:=0;
  carry:=word c; dd:=word d;
  while j<n repeat {
   (lo,hi):=Chain64__MulAdd(carry,z,dd,bits elt(x,at(xs,j)));
   set!(r,at(rs,j),digit lo); carry:=hi; j:=j+1;
  }
  ir:=at(rs,n);
  if ir<limit r then {
   set!(r,ir,digit carry); ir:=next ir; carry:=z;
   while ir<limit r repeat {set!(r,ir,0@Digit); ir:=next ir;}
  }
  digit carry;
 }
 mul!(r:DigitSpanRW,d:Digit,c:Digit):Digit == setMul!(r,coerce(r),d,c);
 addMul!(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit == {
  if length(r)<length(x) then error "digit: insufficient extent";
  rs:=start r;xs:=start x;left:=length x;j:Nat:=0;
  carry:=word c;dd:=word d;
  -- Full-word state: dd*x[j]+r[j]+carry = lo+B*hi. This ordinary
  -- recurrence also covers empty/short spans and exact in-place operation.
  -- Block scheduling belongs to the general compiler, not this algorithm.
  while j<left repeat {
   (lo,hi):=Chain64__MulAdd(carry,bits elt(r,at(rs,j)),dd,bits elt(x,at(xs,j)));
   set!(r,at(rs,j),digit lo);carry:=hi;j:=j+1;
  }
  ir:=at(rs,left);
  if ir=limit r then return digit carry;
  add!(subspan(r,ir,limit r),digit carry);
 }
 subMul!(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit == {
  if length(r)<length(x) then error "digit: insufficient extent";
  rs:=start r; xs:=start x; n:=length x; j:Nat:=0;
  carry:=word c; dd:=word d;
  while j<n repeat {
   (lo,hi):=Chain64__MulSub(carry,bits elt(r,at(rs,j)),dd,bits elt(x,at(xs,j)));
   set!(r,at(rs,j),digit lo); carry:=hi; j:=j+1;
  }
  ir:=at(rs,n);
  if ir=limit r then return digit carry;
  sub!(subspan(r,ir,limit r),digit carry);
 }
 -- Division expresses only the exact mathematical step. The backend may
 -- reuse implementation data when it proves an invariant divisor and the
 -- preceding remainder dependency; no reciprocal or native state is exposed.
 div!(r:DigitSpanRW,d:Digit,c:Digit):Digit == {
  if d=0@Digit or c>=d then error "digit: invalid divisor or remainder";
  import from StorageSpanRep(Digit),NewArray(Digit);
  inline from NewArray(Digit);
  -- Published descriptors and ownership are stable. Capture their authoritative
  -- representation once; in-place payload writes do not invalidate metadata.
  descriptor:StorageSpanRep(Digit):=r pretend StorageSpanRep(Digit);
  owner:NewArray(Digit):=descriptor.data;
  lower:Index:=descriptor.first;upper:Index:=descriptor.last;
  if lower=upper then return c;
  if d=1@Digit then return 0@Digit;
  if upper-lower=1 then {
   if c=0@Digit then {
    (nq,nr):=Nat64__Div(word(elt(owner,lower)) pretend Count,word(d) pretend Count);
    set!(owner,lower,digit(nq pretend Bits));return digit(nr pretend Bits);
   }
   (q,oneRemainder):=Chain64__DivStep(bits elt(owner,lower),word c,word d);
   set!(owner,lower,digit q);return digit oneRemainder;
  }
  i:Index:=upper;carry:=word c;divisor:=word d;
  while i>lower repeat {
   i:=prev i;
   (q,carry):=Chain64__DivStep(bits elt(owner,i),carry,divisor);
   set!(owner,i,digit q);
  }
  digit carry;
 }

 shiftUp!(r:DigitSpanRW,k:Nat,f:Digit):Digit == {
  if k>=width then error "digit: shift must be 0..63";
  if k=0 then {if f~=0@Digit then error "digit: nonzero zero-shift fragment"; return 0;}
  if nonzero? Bits64__ShR(word f,k pretend Count) then error "digit: fragment out of range";
  i:=start r; carry:=word f;
  while i<limit r repeat {
   a:=bits elt(r,i);
   set!(r,i,digit Bits64__Or(Bits64__ShL(a,k pretend Count),carry));
   carry:=Bits64__ShR(a,(width-k) pretend Count); i:=next i;
  }
  digit carry;
 }
 shiftDown!(r:DigitSpanRW,k:Nat,f:Digit):Digit == {
  if k>=width then error "digit: shift must be 0..63";
  if k=0 then {if f~=0@Digit then error "digit: nonzero zero-shift fragment"; return 0;}
  if nonzero? Bits64__ShR(word f,k pretend Count) then error "digit: fragment out of range";
  i:=limit r; carry:=word f;
  mask:=Bits64__ShR(Bits64__Ones(),(width-k) pretend Count);
  while i>start r repeat {
   i:=prev i; a:=bits elt(r,i);
   set!(r,i,digit Bits64__Or(Bits64__ShR(a,k pretend Count),Bits64__ShL(carry,(width-k) pretend Count)));
   carry:=Bits64__And(a,mask);
  }
  digit carry;
 }
 setShiftUp!(r:DigitSpanRW,x:DigitSpan,k:Nat,f:Digit):Digit == {
  if length(r)<length(x) then error "digit: insufficient extent";
  if k>=width then error "digit: shift must be 0..63";
  ir:=start r;ix:=start x;
  if k=0 then {
   if f~=0@Digit then error "digit: nonzero zero-shift fragment";
   while ix<limit x repeat {set!(r,ir,elt(x,ix));ir:=next ir;ix:=next ix;}
   while ir<limit r repeat {set!(r,ir,0@Digit);ir:=next ir;}
   return 0;
  }
  if nonzero? Bits64__ShR(word f,k pretend Count) then error "digit: fragment out of range";
  carry:=word f;
  while ix<limit x repeat {
   a:=bits elt(x,ix);
   set!(r,ir,digit Bits64__Or(Bits64__ShL(a,k pretend Count),carry));
   carry:=Bits64__ShR(a,(width-k) pretend Count);ir:=next ir;ix:=next ix;
  }
  while ir<limit r repeat {set!(r,ir,digit carry);carry:=z;ir:=next ir;}
  digit carry;
 }
 setShiftDown!(r:DigitSpanRW,x:DigitSpan,k:Nat,f:Digit):Digit == {
  nr:=length r;nx:=length x;
  if nr<nx then error "digit: insufficient extent";
  if k>=width then error "digit: shift must be 0..63";
  rs:=start r;xs:=start x;
  if k=0 then {
   if f~=0@Digit then error "digit: nonzero zero-shift fragment";
   j:Nat:=0;
   while j<nx repeat {set!(r,at(rs,j),elt(x,at(xs,j)));j:=j+1;}
   while j<nr repeat {set!(r,at(rs,j),0@Digit);j:=j+1;}
   return 0;
  }
  if nonzero? Bits64__ShR(word f,k pretend Count) then error "digit: fragment out of range";
  j:=nr;carry:=word f;
  while j>nx repeat {j:=j-1;set!(r,at(rs,j),digit Bits64__ShL(carry,(width-k) pretend Count));carry:=z;}
  mask:=Bits64__ShR(Bits64__Ones(),(width-k) pretend Count);
  while j>0 repeat {
   j:=j-1;a:=bits elt(x,at(xs,j));
   set!(r,at(rs,j),digit Bits64__Or(Bits64__ShR(a,k pretend Count),Bits64__ShL(carry,(width-k) pretend Count)));
   carry:=Bits64__And(a,mask);
  }
  digit carry;
 }
}

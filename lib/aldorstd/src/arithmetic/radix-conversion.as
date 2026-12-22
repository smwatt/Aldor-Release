---- radix-conversion.as: library RadixParams "radix-parameters.ao".
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library RadixParams "radix-parameters.ao"
#library RadixDigits "digit-arithmetic.ao"
import from RadixParams,RadixDigits;

+++ Nonallocating conversion of unsigned magnitudes and grouped radix digits.
+++ Native and grouped digits are least significant first. Sources are initialized
+++ and preserved; high zero digits and empty zero inputs are permitted.
+++ Results and workspace must be disjoint from the source and each other.
+++ Overwrite the ENTIRE result extent, zeroing unused high cells. No previous
+++ result/workspace contents are required. Return the actual nonzero-digit extent,
+++ with used=0 for zero; public array publication supplies its single zero digit.
+++ All maps are ordinary maps over native-word digits, counts and indices.
RadixAlgorithm:Category==with {
 +++ Capacity for conversion OUT of a native magnitude of significant bit length.
 +++ The supplied radix is used directly; zero denotes the native radix2^W.
 +++ Error "Invalid radix base" for radix one. Error
 +++ "Radix conversion size overflow" for an unrepresentable result extent.
 fromNativeCapacity:(bits:Nat,radix:Nat)->(capacity:Nat);
 +++ Sufficient workspace; bits must be the source's significant bit length.
 +++ xLength is physical, including high zero padding. Require ceil(bits/W)<=xLength.
 +++ Errors: "Invalid radix base", "Radix conversion size overflow".
 fromNativeWorkspaceSize:(xLength:Nat,bits:Nat,radix:Nat)->(digits:Nat);
 +++ Convert magnitude x to the supplied actual radix. Require the capacity/query
 +++ bounds above. No allocation, including entry and recursive calls.
 +++ Errors: "Invalid radix base", "Radix conversion size overflow".
 fromNative!:(r:DigitSpanRW,x:DigitSpan,radix:Nat,workspace:DigitSpanRW)->(used:Nat);
 +++ Capacity/workspace for the inverse conversion of a physical group extent.
 +++ Require radix~=1; zero denotes beta. Each input digit must be<radix,
 +++ or may be any Nat when radix=0.
 +++ Errors: "Invalid radix base", "Radix conversion size overflow".
 toNativeCapacity:(groups:Nat,radix:Nat)->(capacity:Nat);
 +++ Errors as for toNativeCapacity; validate parameters before size arithmetic.
 toNativeWorkspaceSize:(groups:Nat,radix:Nat)->(digits:Nat);
 +++ Inverse grouped conversion. Accept high zero digits; no grouping power is inferred.
 +++ Require the capacity/workspace bounds above. Empty input represents zero.
 +++ Errors as for toNativeCapacity; "Invalid radix digit" for a digit>=radix (except the full native radix).
 toNative!:(r:DigitSpanRW,x:DigitSpan,radix:Nat,workspace:DigitSpanRW)->(used:Nat);
}

-- Private array/offset implementation boundary, as in the arithmetic cores.
-- Avoid escaping newly constructed descriptors when a leaf remains out of line.
ClassicalRadixCore:with {
 from!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,radix:Nat)->Nat;
 +++ Internal bounded leaf. Require x<radix^groupLimit and nr>=groupLimit;
 +++ interpret radix zero as beta. The recursive split proves this bound,
 +++ which can be tighter than ceil(bitLength(x)/floor(log2(groupRadix))).
 fromBounded!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,radix:Nat,groupLimit:Nat)->Nat;
 into!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,radix:Nat)->Nat;
 +++ Private native64 fixed-divisor experiment. For d>1 return the two digits
 +++ of floor(beta^2/d), low first. d=1 uses an identity sentinel (0,0).
 reciprocal:(divisor:Nat)->(low:Nat,high:Nat);
 +++ Divide in place with a prepared reciprocal. Require d>0, remainderIn<d,
 +++ and the reciprocal above. N*floor(beta^2/d)/beta^2 underestimates each
 +++ quotient digit by at most one, because N<beta^2. Correct with at most one
 +++ subtract-d/increment-q. Return remainder<d; allocate no storage.
 divideReciprocal!:(r:NewArray(Digit),rs:Index,nr:Nat,divisor:Nat,
                    remainderIn:Nat,reciprocalLow:Nat,reciprocalHigh:Nat)->Nat;
}==add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,RadixParameters,DigitArithmetic;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 Bits==>Bits64$MachineNew;
 Bit==>Bits1$MachineNew;
 import {Chain64__MulLoHI:(Bits,Bits)->(Bits,Bits);
         Chain64__DivStep:(Bits,Bits,Bits)->(Bits,Bits);
         Bits64__AddCarry:(Bit,Bits,Bits)->(Bits,Bit);
         Bits64__SubBorrow:(Bit,Bits,Bits)->(Bits,Bit);
         Bits1__Zero:()->Bit;
         Convert64__ZeroExtend1:Bit->Bits;} from Builtin;
 reciprocal(d:Nat):(Nat,Nat)=={
  if wordBits~=(64@SingleInteger pretend Nat) then error "Radix: native64 reciprocal kernel required";
  if d=0 then error "Radix: zero divisor";
  if d=1 then return(0,0);
  (hi,remainder):=Chain64__DivStep(0@Nat pretend Bits,1@Nat pretend Bits,d pretend Bits);
  (lo,remainder):=Chain64__DivStep(0@Nat pretend Bits,remainder,d pretend Bits);
  (lo pretend Nat,hi pretend Nat);
 }
 divideReciprocal!(r:NewArray(Digit),rs:Index,n:Nat,d:Nat,remainderIn:Nat,zl:Nat,zh:Nat):Nat=={
  if d=0 then error "Radix: zero divisor";
  if remainderIn>=d then error "Radix: invalid incoming remainder";
  if d=1 then return 0;
  remainder:=remainderIn;i:=n;
  while i>0 repeat {
   i:=i-1;a:=coerce(get(r,rs,i))$Digit;
   (unused,p00hi):=Chain64__MulLoHI(a pretend Bits,zl pretend Bits);
   (p01lo,p01hi):=Chain64__MulLoHI(a pretend Bits,zh pretend Bits);
   (p10lo,p10hi):=Chain64__MulLoHI(remainder pretend Bits,zl pretend Bits);
   (s,c1):=Bits64__AddCarry(Bits1__Zero(),p00hi,p01lo);
   (unused,c2):=Bits64__AddCarry(Bits1__Zero(),s,p10lo);
   -- This is word two of N*z. Its higher word is zero since N<d*beta,
   -- z<=beta^2/d. Thus the complete quotient estimate fits one digit.
   q:Nat:=(p01hi pretend Nat)+(p10hi pretend Nat)+remainder*zh+(Convert64__ZeroExtend1(c1) pretend Nat)+(Convert64__ZeroExtend1(c2) pretend Nat);
   (pl,ph):=Chain64__MulLoHI(q pretend Bits,d pretend Bits);
   (rl,borrow):=Bits64__SubBorrow(Bits1__Zero(),a pretend Bits,pl);
   (rh,unusedBorrow):=Bits64__SubBorrow(borrow,remainder pretend Bits,ph);
   if (rh pretend Nat)~=0 or (rl pretend Nat)>=d then {
    (rl,borrow):=Bits64__SubBorrow(Bits1__Zero(),rl,d pretend Bits);q:=q+1;
   }
   remainder:=rl pretend Nat;put!(r,rs,i,coerce(q)$Digit);
  }
  remainder;
 }
 local at(s:Index,n:Nat):Index==s+(n pretend Int);
 local get(a:NewArray(Digit),s:Index,i:Nat):Digit==elt(a,at(s,i));
 local put!(a:NewArray(Digit),s:Index,i:Nat,d:Digit):()=={set!(a,at(s,i),d);}
 ro(a,s,n) ==> (span(a,s,at(s,n))@DigitSpan);
 rw(a,s,n) ==> (span(a,s,at(s,n))@DigitSpanRW);
 local zero!(a:NewArray(Digit),s:Index,n:Nat):()=={i:Nat:=0;while i<n repeat {put!(a,s,i,0);i:=i+1;}}
 from!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,b:Nat):Nat=={
  h:=bitLength(ro(x,xs,nx))$DigitArithmetic;
  fromBounded!(r,rs,nr,x,xs,nx,b,groupCapacity(h,b));
 }
 fromBounded!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,b:Nat,g:Nat):Nat=={
  (d,full?,bits,ell,upper):=radixInfo(b)$RadixParameters;
  h:=bitLength(ro(x,xs,nx))$DigitArithmetic;
  if nr<g then error "Radix: insufficient result";
  if h=0 then {zero!(r,rs,nr);return 0;}
  if bits>0 then {
   u:=ceiling(h,bits);i:Nat:=0;
   if bits=wordBits then while i<u repeat {put!(r,rs,i,get(x,xs,i));i:=i+1;}
   else while i<u repeat {put!(r,rs,i,radixDigit(ro(x,xs,nx),coerce(i)$Index,bits)$DigitArithmetic);i:=i+1;}
   i:=u;while i<nr repeat {put!(r,rs,i,0);i:=i+1;}return u;
  }
  u:=significantDigits(ro(x,xs,nx));i:Nat:=0;
  while i<u repeat {put!(r,rs,i,get(x,xs,i));i:=i+1;}
  -- Reuse floor(beta^2/D) across ALL divisions in this conversion. The
  -- native64 kernel's precision/correction proof is documented above. Other
  -- widths retain the generic digit-division path; grouping stays width-neutral.
  useReciprocal?:Boolean:=wordBits=(64@SingleInteger pretend Nat) and u>=(2@SingleInteger pretend Nat);
  zl:Nat:=0;zh:Nat:=0;if useReciprocal? then (zl,zh):=reciprocal d;
  cursor:=g;
  -- After j divisions q=floor(x/D^j), used(q)+j<=G, since x<D^G.
  -- The quotient occupies [0,u), the reversed groups [cursor,G).
  -- D<beta implies at most ONE high native digit disappears per division.
  while u>0 repeat {
   remainder:Digit:=if useReciprocal? then coerce(divideReciprocal!(r,rs,u,d,0@Nat,zl,zh))$Digit
                   else div!(rw(r,rs,u),coerce(d)$Digit,0@Digit);
   if get(r,rs,u-1)=0@Digit then u:=u-1;
   cursor:=cursor-1;
   if u>cursor then error "Radix: shared-storage invariant";
   put!(r,rs,cursor,remainder);
  }
  used:=g-cursor;i:=cursor;j:=g;
  while i<j repeat {j:=j-1;if i<j then {v:=get(r,rs,i);put!(r,rs,i,get(r,rs,j));put!(r,rs,j,v);}i:=i+1;}
  i:=0;while i<used repeat {put!(r,rs,i,get(r,rs,cursor+i));i:=i+1;}
  while i<nr repeat {put!(r,rs,i,0);i:=i+1;}used;
 }
 into!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,t:Nat,b:Nat):Nat=={
  (d,full?,bits,ell,upper):=radixInfo(b)$RadixParameters;
  if nr<nativeCapacity(t,b) then error "Radix: insufficient result";
  i:Nat:=0;while i<t repeat {
   if not full? and coerce(get(x,xs,i))$Digit>=d then error "Invalid radix digit";i:=i+1;
  }
  if bits>0 then {
   zero!(r,rs,nr);i:=0;
   if bits=wordBits then while i<t repeat {put!(r,rs,i,get(x,xs,i));i:=i+1;}
   else {
    position:Nat:=0;offset:Nat:=0;
    while i<t repeat {
     previous:=get(r,rs,position);put!(r,rs,position,get(x,xs,i));high:Digit:=0;
     if offset>0 then high:=shiftUp!(rw(r,at(rs,position),1@Nat),offset,previous);
     if position+1<nr then put!(r,rs,position+1,high);
     offset:=offset+bits;if offset>=wordBits then {offset:=offset-wordBits;position:=position+1;}
     i:=i+1;
    }
   }
   return significantDigits(ro(r,rs,nr));
  }
  used:Nat:=0;i:=t;
  while i>0 repeat {
   i:=i-1;carry:=mul!(rw(r,rs,used),coerce(d)$Digit,get(x,xs,i));
   if carry~=0@Digit then {if used=nr then error "Radix: native capacity invariant";put!(r,rs,used,carry);used:=used+1;}
  }
  i:=used;while i<nr repeat {put!(r,rs,i,0);i:=i+1;}used;
 }
}

+++ Classical conversion with no auxiliary digit workspace. Output conversion
+++ shares one destination between shrinking native quotient and growing groups.
+++ Power-of-two bases use direct extraction/packing; a full-word group is a copy.
ClassicalRadixConversion:RadixAlgorithm==add {
 import from Nat,DigitSpan,DigitSpanRW,RadixParameters,ClassicalRadixCore;
 inline from Nat,DigitSpan,DigitSpanRW;
 Layout==>StorageSpanRep(Digit);import from Layout;
 fromNativeCapacity(h:Nat,b:Nat):Nat==groupCapacity(h,b);
 fromNativeWorkspaceSize(nx:Nat,h:Nat,b:Nat):Nat=={
  if ceiling(h,wordBits)>nx then error "Radix: invalid bit bound";
  n:=groupCapacity(h,b);0;
 }
 toNativeCapacity(t:Nat,b:Nat):Nat==nativeCapacity(t,b);
 toNativeWorkspaceSize(t:Nat,b:Nat):Nat=={n:=nativeCapacity(t,b);0;}
 fromNative!(r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat=={
  rr:=r pretend Layout;xx:=x pretend Layout;
  from!(rr.data,rr.first,length r,xx.data,xx.first,length x,b)$ClassicalRadixCore;
 }
 toNative!(r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat=={
  rr:=r pretend Layout;xx:=x pretend Layout;
  into!(rr.data,rr.first,length r,xx.data,xx.first,length x,b)$ClassicalRadixCore;
 }
}

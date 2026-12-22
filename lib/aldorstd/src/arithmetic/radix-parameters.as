---- radix-parameters.as: Aldor support for radix parameters.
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

+++ Native-word radix/capacity mathematics. A conversion radix of zero means
+++ beta=2^wordBits; radix one is invalid. Text grouping is a separate utility.
RadixParameters:with {
 wordBits:Nat;
 +++ Maximal text grouping base^power<=beta; equality uses groupRadix=0.
 +++ Require base>=2. Error "Invalid radix base" otherwise. No allocation.
 grouping:(base:Nat)->(power:Nat,groupRadix:Nat,fullWord?:Boolean,
                       binaryBits:Nat,floorBits:Nat,ceilBits:Nat);
 +++ Validate an ACTUAL conversion radix. Zero denotes beta; one is invalid.
 +++ Error "Invalid radix base" for radix one, before result allocation.
 validateRadix:(radix:Nat)->();
 +++ Radix information, with zero denoting beta. No powers are inferred.
 +++ Error "Invalid radix base" for radix one. No allocation.
 radixInfo:(radix:Nat)->(digitRadix:Nat,fullWord?:Boolean,
                         binaryBits:Nat,floorBits:Nat,ceilBits:Nat);
 +++ Sufficient converted capacity ceil(bits/floor(log2(radix))). Zero needs
 +++ one public digit; computational zero has used=0. Zero radix denotes beta.
 +++ Errors "Invalid radix base", "Radix conversion size overflow".
 groupCapacity:(bits:Nat,radix:Nat)->(capacity:Nat);
 +++ Sufficient native capacity, including recursive rounding. Zero radix=beta.
 +++ Errors "Invalid radix base", "Radix conversion size overflow".
 nativeCapacity:(digits:Nat,radix:Nat)->(capacity:Nat);
 +++ ceil(count*bits/wordBits), without overflowing count*bits.
 nativeBound:(count:Nat,bits:Nat)->Nat;
 +++ Checked size arithmetic. Error "Radix conversion size overflow".
 checkedAdd:(a:Nat,b:Nat)->Nat;
 +++ Checked size arithmetic. Error "Radix conversion size overflow".
 checkedMul:(a:Nat,b:Nat)->Nat;
 ceiling:(a:Nat,b:Nat)->Nat;
 +++ Validate managed-array element/byte extents. Error
 +++ "Radix conversion size overflow" for unrepresentable storage.
 storageSize:(digits:Nat)->Nat;
}==add {
 import from Nat,Int,Boolean,SingleInteger;
 inline from Nat;
 U==>NatW$MachineNew;
 import {SizeOfWord:()->SingleInteger;
         SIntLength:SingleInteger->SingleInteger;
         SIntAnd:(SingleInteger,SingleInteger)->SingleInteger;
         NatW__AddChk:(U,U)->(U,Bits1$MachineNew);
         NatW__MulChk:(U,U)->(U,Bits1$MachineNew);} from Builtin;
 two==>(2@SingleInteger pretend Nat);
 wordBits:Nat==(SizeOfWord() pretend Nat)*(8@SingleInteger pretend Nat);
 local arrayLimit:Nat==((max$Int)@Int pretend Nat) quo (SizeOfWord() pretend Nat)-1;
 checkedAdd(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__AddChk(a pretend U,b pretend U);
  if not(ok pretend Boolean) then error "Radix conversion size overflow";v pretend Nat;
 }
 checkedMul(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__MulChk(a pretend U,b pretend U);
  if not(ok pretend Boolean) then error "Radix conversion size overflow";v pretend Nat;
 }
 storageSize(n:Nat):Nat=={
  if n>arrayLimit then
   error "Radix conversion size overflow";
  n;
 }
 ceiling(a:Nat,b:Nat):Nat=={
  if b=0 then error "Radix: zero size divisor";
  checkedAdd(a quo b,if a rem b=0 then 0@Nat else 1@Nat);
 }
 nativeBound(n:Nat,b:Nat):Nat=={
  if b=0 or b>wordBits then error "Radix: invalid bit bound";
  checkedAdd(checkedMul(n quo wordBits,b),ceiling(checkedMul(n rem wordBits,b),wordBits));
 }
 local floorLog(b:Nat):Nat=={
  -- SIntLength is native-word bit length, not a floating logarithm. Only
  -- positive signed-representable values cross that boundary; handle the
  -- unsigned high bit separately. Thus this works for W=32 as well as W=64.
  if b>((max$Int)@Int pretend Nat) then wordBits-1
  else (SIntLength(b pretend SingleInteger) pretend Nat)-1;
 }
 local binaryWidth(b:Nat):Nat=={
  -- Legacy native-word bitwise AND preserves Word bit patterns, including
  -- the unsigned high bit. No signed overflow or signed shift is performed.
  if SIntAnd(b pretend SingleInteger,(b-1) pretend SingleInteger)=0 then floorLog b else 0;
 }
 local powerTwo(exponent:Nat):Nat=={
  -- Require exponent<W. All intermediate exponents are <=exponent, so every
  -- multiplication fits Nat. Skip the final square: it might construct 2^W.
  value:Nat:=1;factor:Nat:=two;e:=exponent;
  while e>0 repeat {
   if e rem two=1 then value:=value*factor;e:=e quo two;
   if e>0 then factor:=factor*factor;
  }
  value;
 }
 grouping(b:Nat):(Nat,Nat,Boolean,Nat,Nat,Nat)=={
  if b<two then error "Invalid radix base";
  s:=binaryWidth b;
  if s>0 then {
   k:=wordBits quo s;bits:=s*k;full?:Boolean:=bits=wordBits;
   d:Nat:=if full? then 0@Nat else powerTwo(bits);
   return (k,d,full?,bits,bits,bits);
  }
  d:Nat:=1;k:Nat:=0;bound:Nat:=max@Nat quo b;
  while d<=bound repeat {d:=d*b;k:=k+1;}
  ell:Nat:=floorLog d;
  (k,d,false,0,ell,ell+1);
 }
 validateRadix(d:Nat):()=={if d=1 then error "Invalid radix base";}
 radixInfo(d:Nat):(Nat,Boolean,Nat,Nat,Nat)=={
  validateRadix d;
  if d=0 then return(0,true,wordBits,wordBits,wordBits);
  bits:=binaryWidth d;ell:=floorLog d;
  (d,false,bits,ell,if bits>0 then ell else ell+1);
 }
 groupCapacity(h:Nat,b:Nat):Nat=={
  (d,full?,bits,ell,upper):=radixInfo b;
  storageSize(if h=0 then 1 else ceiling(h,ell));
 }
 nativeCapacity(t:Nat,b:Nat):Nat=={
  (d,full?,bits,ell,upper):=radixInfo b;
  if t=0 then return 0;
  n:=nativeBound(t,upper);
  storageSize(if bits>0 or n=t then n else checkedAdd(n,1));
 }
}

---- integer-float.as: Integer-side IEEE interchange. Raw floating maps are
---- packed; all computation.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Integer-side IEEE interchange. Raw floating maps are packed; all computation
-- uses exact integer significands/bits, never decimal or historical BInt.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/integer-rep.as"
#library CoreLib "integer-core.ao"
import from CoreLib;
IntegerFloat:with {
 +++ Exact finite binary32/64 decoding. wide=false selects32, true selects64.
 +++ Modes:0 toward zero,1 nearest with HALF TIES TOWARD ZERO (legacy),
 +++ 2 up,3 down,4 any (chosen zero),5 explicit nearest-even.
 +++ Error "Integer: invalid rounding mode" or "Integer: nonfinite floating conversion".
 fromBits:(bits:Nat,wide?:Boolean,mode:Int)->BValue;
 +++ Correctly round an Integer into binary32/64 bits, once, with the explicit
 +++ supplied mode. The legacy nearest-INTEGER rule concerns fromBits; output
 +++ mode5 nearest-even is separately validated, not inferred from that rule.
 +++ Same modes as fromBits; mode1 has halfway-toward-zero. Error
 +++ "Integer: floating overflow" if the rounded result would be nonfinite.
 toBits:(value:BValue,wide?:Boolean,mode:Int)->Nat;
 +++ Signed storage-width-scaled significand: normal hidden one included,
 +++ subnormal hidden one OMITTED. Scaling is2^(width-fractionBits).
 +++ Zero's mantissa is canonical0. Nonfinite input is an explicit error.
 mantissaBits:(bits:Nat,wide?:Boolean)->BValue;
 +++ Exponent matching mantissaBits exactly: normal unbiased-width;
 +++ subnormal1-bias-width. For either signed zero retain legacy exponent -bias.
 +++ Nonfinite input is an explicit error.
 exponentBits:(bits:Nat,wide?:Boolean)->BValue;
 +++ Primitive floating interoperability; packed arguments/results preserve
 +++ SFlo/DFlo native registers. truncate/round use modes as above; toSFlo and
 +++ toDFlo are explicitly nearest-even utilities, NOT the compatibility facade.
 +++ Errors as the bit operations above.
 truncateSFlo:Flo32$MachineNew ->* BValue;
 truncateDFlo:Flo64$MachineNew ->* BValue;
 roundSFlo:(Flo32$MachineNew,IntW$MachineNew)->* BValue;
 roundDFlo:(Flo64$MachineNew,IntW$MachineNew)->* BValue;
 toSFlo:BValue ->* Flo32$MachineNew;
 toDFlo:BValue ->* Flo64$MachineNew;
}==add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,IntegerCore;
 inline from Nat,Int,Index,Digit;
 import {Bits32__BitcastFlo32:Bits32$MachineNew->Flo32$MachineNew;
         Flo32__BitcastBits32:Flo32$MachineNew->Bits32$MachineNew;
         Bits64__BitcastFlo64:Bits64$MachineNew->Flo64$MachineNew;
         Flo64__BitcastBits64:Flo64$MachineNew->Bits64$MachineNew;} from Builtin;
 raw(x:BValue):BValue==x;box(x:BValue):BValue==x;
 raw(x:Flo32$MachineNew):Flo32$MachineNew==x;box(x:Flo32$MachineNew):Flo32$MachineNew==x;
 raw(x:Flo64$MachineNew):Flo64$MachineNew==x;box(x:Flo64$MachineNew):Flo64$MachineNew==x;
 raw(x:IntW$MachineNew):IntW$MachineNew==x;box(x:IntW$MachineNew):IntW$MachineNew==x;
 local powerTwo(n:Nat):Nat=={
  if n=0 then return 1;
  Bits64__ShL(1@Nat pretend BBits,n pretend BNat) pretend Nat;
 }
 local left(x:Nat,n:Nat):Nat==if n=0 then x else Bits64__ShL(x pretend BBits,n pretend BNat) pretend Nat;
 local right(x:Nat,n:Nat):Nat==if n=0 then x else Bits64__ShR(x pretend BBits,n pretend BNat) pretend Nat;
 local parameters(wide:Boolean):(Nat,Nat,Int,Nat)=={
  if wide then (52@SingleInteger pretend Nat,11@SingleInteger pretend Nat,1023@SingleInteger pretend Int,64@SingleInteger pretend Nat)
  else (23@SingleInteger pretend Nat,8@SingleInteger pretend Nat,127@SingleInteger pretend Int,32@SingleInteger pretend Nat);
 }
 local decode(bits:Nat,wide:Boolean):(Nat,Int,Boolean,Nat,Nat)=={
  (f,e,bias,width):=parameters wide;
  if not wide and bits>(4294967295@SingleInteger pretend Nat) then error "Integer: invalid binary32 bits";
  hidden:=powerTwo f;field:=right(bits,f) rem powerTwo(e);fraction:=bits rem hidden;
  if field=powerTwo(e)-1 then error "Integer: nonfinite floating conversion";
  neg:Boolean:=bits>=powerTwo(width-1);
  sig:=fraction+(if field=0 then 0@Nat else hidden);
  exp:Int:=(if field=0 then 1@Int else field pretend Int)-bias-(f pretend Int);
  (sig,exp,neg,field,fraction);
 }
 local checkMode(m:Int):()==if m<0 or m>(5@SingleInteger pretend Int) then error "Integer: invalid rounding mode";
 local increment?(mode:Int,neg:Boolean,whole:Nat,guard:Boolean,sticky:Boolean):Boolean=={
  if not guard and not sticky then false;
  else if mode=1 then guard and sticky;
  else if mode=(5@SingleInteger pretend Int) then guard and (sticky or whole rem (2@SingleInteger pretend Nat)~=0);
  else if mode=(2@SingleInteger pretend Int) then not neg;
  else if mode=(3@SingleInteger pretend Int) then neg;
  else false;
 }
 fromBits(bits:Nat,wide:Boolean,mode:Int):BValue=={
  checkMode mode;(sig,exp,neg,field,fraction):=decode(bits,wide);
  if exp>=0 then return fromBinaryWord(sig,exp pretend Nat,neg)$IntegerCore;
  k:Nat:=(-exp) pretend Nat;whole:Nat:=0;guard:Boolean:=false;sticky:Boolean:=false;
  if k>=(64@SingleInteger pretend Nat) then sticky:=sig~=0;
  else {
   whole:=right(sig,k);half:=powerTwo(k-1);remainder:=sig rem powerTwo(k);
   guard:=remainder>=half;sticky:=remainder rem half~=0;
  }
  if increment?(mode,neg,whole,guard,sticky) then whole:=whole+1;
  fromBinaryWord(whole,0@Nat,neg)$IntegerCore;
 }
 mantissaBits(bits:Nat,wide:Boolean):BValue=={
  (sig,exp,neg,field,fraction):=decode(bits,wide);(f,e,bias,width):=parameters wide;
  fromBinaryWord(sig,width-f,neg)$IntegerCore;
 }
 exponentBits(bits:Nat,wide:Boolean):BValue=={
  (sig,exp,neg,field,fraction):=decode(bits,wide);(f,e,bias,width):=parameters wide;
  out:Int:=if sig=0 then -bias else (if field=0 then 1@Int else field pretend Int)-bias-(width pretend Int);
  fromSigned(out)$IntegerCore;
 }
 local word(x:BValue,i:Nat):Nat==coerce(radixDigit(x,coerce(i)$Index,64@SingleInteger pretend Nat)$IntegerCore)$Digit;
 local lowBits?(x:BValue,count:Nat):Boolean=={
  n:=count quo (64@SingleInteger pretend Nat);k:=count rem (64@SingleInteger pretend Nat);i:Nat:=0;
  while i<n repeat {if word(x,i)~=0 then return true;i:=i+1;}
  k~=0 and word(x,n) rem powerTwo(k)~=0;
 }
 toBits(x:BValue,wide:Boolean,mode:Int):Nat=={
  checkMode mode;(f,e,bias,width):=parameters wide;h:=bitLength(x)$IntegerCore;
  if h=0 then return 0;
  if h>((bias+1) pretend Nat) then error "Integer: floating overflow";
  neg:=negative?(x)$IntegerCore;precision:=f+1;sig:Nat:=0;
  if h<=precision then sig:=left(word(x,0),precision-h);
  else {
   discarded:=h-precision;sig:=bits(x,discarded,precision)$IntegerCore;
   guard:=bits(x,discarded-1,1@Nat)$IntegerCore~=0@Nat;
   sticky:=lowBits?(x,discarded-1);
   if increment?(mode,neg,sig,guard,sticky) then sig:=sig+1;
   if sig=powerTwo(precision) then {sig:=right(sig,1);h:=h+1;}
  }
  exponent:Int:=(h pretend Int)-1+bias;
  if exponent>=((powerTwo(e)-1) pretend Int) then error "Integer: floating overflow";
  sign:=if neg then powerTwo(width-1) else 0@Nat;
  sign+(exponent pretend Nat)*powerTwo(f)+sig-powerTwo(f);
 }
 truncateSFlo(x:Flo32$MachineNew):* BValue==fromBits(Flo32__BitcastBits32(x) pretend Nat,false,0@Int);
 truncateDFlo(x:Flo64$MachineNew):* BValue==fromBits(Flo64__BitcastBits64(x) pretend Nat,true,0@Int);
 roundSFlo(x:Flo32$MachineNew,m:IntW$MachineNew):* BValue==fromBits(Flo32__BitcastBits32(x) pretend Nat,false,m pretend Int);
 roundDFlo(x:Flo64$MachineNew,m:IntW$MachineNew):* BValue==fromBits(Flo64__BitcastBits64(x) pretend Nat,true,m pretend Int);
 toSFlo(x:BValue):* Flo32$MachineNew==Bits32__BitcastFlo32(toBits(x,false,5@SingleInteger pretend Int) pretend Bits32$MachineNew);
 toDFlo(x:BValue):* Flo64$MachineNew==Bits64__BitcastFlo64(toBits(x,true,5@SingleInteger pretend Int) pretend Bits64$MachineNew);
}

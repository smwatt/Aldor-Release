---- bint-compatibility.as: Transitional mathematical adapter. This does not
---- change FOAM's carrier ABI.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Transitional mathematical adapter. This does not change FOAM's carrier ABI.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/integer-rep.as"
#library Big "new-integer.ao"
#library Core "integer-core.ao"
#library Syntax "number-scan.ao"
import from Big,Core,Syntax;
BIntCompatibility:with {
 +++ Legacy Length returns one for zero; otherwise magnitude bit length.
 length:(value:BValue)->Nat;
 +++ True iff the mathematical value fits Int, including min(Int).
 +++ This is independent of immediate Box representability.
 isSingle?:(value:BValue)->Boolean;
 +++ Checked Machine conversion, including min(Int). The Machine interface
 +++ specifies overflow; error "Integer: not representable as Int".
 toSInt:(value:BValue)->Int;
 +++ Explicit diagnostic legacy wrapping conversion; never the checked export.
 lowSInt:(value:BValue)->Int;
 +++ Fused immutable x*y+z. No published temporary product.
 timesPlus:(x:BValue,y:BValue,z:BValue)->BValue;
 +++ Nonnegative machine/arbitrary exponent, 0^0=1. Errors
 +++ "Integer: negative exponent". Preserve operands.
 power:(value:BValue,exponent:Int)->BValue;
 power:(value:BValue,exponent:BValue)->BValue;
 +++ Canonical modular power in [0,abs(modulus)); exponent>=0, modulus~=0.
 +++ Errors "Integer: negative exponent", "Integer: zero modulus".
 powerMod:(value:BValue,exponent:BValue,modulus:BValue)->BValue;
 +++ Positive shift moves magnitude up; negative moves it down, truncating
 +++ towards zero. Explicit MAGNITUDE contract; min(Int) is handled safely.
 +++ Errors for unrepresentable left-shift storage, before allocation.
 shiftMagnitude:(value:BValue,count:Int)->BValue;
 +++ Historical native MAGNITUDE bit inspection, including negative values.
 +++ Negative positions are false. This intentionally differs from NewInteger
 +++ bit?, which retains infinite two's-complement semantics.
 bit?:(value:BValue,position:Int)->Boolean;
 +++ Low count magnitude bits of abs(value), for count>=0. This is unsigned
 +++ bit extraction, NOT signed remainder; identical for immediate/allocated.
 +++ count=0 gives zero, large count returns abs(value). Negative count error
 +++ "BInt compatibility: negative shift remainder count". Compatibility only;
 +++ no corresponding permanent NewInteger export is introduced.
 shiftRem:(value:BValue,count:Int)->BValue;
 +++ Legacy decimal-prefix grammar: ASCII whitespace, optional minus, decimal
 +++ digits only. Offset/next are zero-based. No digits gives zero and the
 +++ position after whitespace/sign. Parsing reuses the existing Aldor scanner;
 +++ one bounded substring adapts its grammar, never a second number lexer.
 +++ Error "BInt compatibility: invalid scan position" for offset outside input.
 scanDecimal:(text:String,offset:Int)->(value:BValue,next:Int);
 +++ Full Aldor integer syntax, including radix/underscores. Reject malformed
 +++ input using the existing scanner's library errors; require complete input.
 fromLiteral:(text:String)->BValue;
 +++ Decimal text including a leading minus when needed, no prefix. Managed
 +++ String storage; caller must not destructively free a shared result.
 formatDecimal:(value:BValue)->String;
 +++ Managed immutable values may be aliased: disposal does nothing. This
 +++ export does NOT repair Builtin BIntDispose's existing raw Free lowering.
 dispose!:(value:BValue)->();
}==add {
 import from Int,Nat,Index,Digit,Boolean,SingleInteger,Character,String,NewInteger,IntegerCore;
 inline from Int,Nat,Index,Digit,NewInteger;
 length(x:BValue):Nat==max(1@Nat,bitLength(x)$IntegerCore);
 isSingle?(x:BValue):Boolean=={
  h:=bitLength(x)$IntegerCore;w:Nat:=NativeWordWidth;
  if h<w then return true;
  if h>w or not (negative?(x)$IntegerCore) then return false;
  bits(x,0@Nat,NativeWordWidth)$IntegerCore=((max@Int pretend Nat)+1);
 }
 toSInt(x:BValue):Int==toSigned(x)$IntegerCore;
 lowSInt(x:BValue):Int=={
  v:=bits(x,0@Nat,NativeWordWidth)$IntegerCore;
  (if negative?(x)$IntegerCore then 0@Nat-v else v) pretend Int;
 }
 timesPlus(x:BValue,y:BValue,z:BValue):BValue==timesPlus(x,y,z)$IntegerCore;
 power(x:BValue,k:Int):BValue=={
  if k<0 then error "Integer: negative exponent";
  power(x pretend NewInteger,k pretend Nat)$NewInteger pretend BValue;
 }
 power(x:BValue,k:BValue):BValue==((x pretend NewInteger)^(k pretend NewInteger)) pretend BValue;
 powerMod(x:BValue,k:BValue,m:BValue):BValue==powMod(x pretend NewInteger,k pretend NewInteger,m pretend NewInteger)$NewInteger pretend BValue;
 shiftMagnitude(x:BValue,k:Int):BValue=={
  if k<0 then shiftDown(x,0@Nat-(k pretend Nat))$IntegerCore
  else shiftUp(x,k pretend Nat)$IntegerCore;
 }
 bit?(x:BValue,k:Int):Boolean=={
  if k<0 then false else bits(x,k pretend Nat,1@Nat)$IntegerCore~=0@Nat;
 }
 shiftRem(x:BValue,k:Int):BValue=={
  if k<0 then error "BInt compatibility: negative shift remainder count";
  magnitudeLow(x,k pretend Nat)$IntegerCore;
 }
 scanDecimal(s:String,offset:Int):(BValue,Int)=={
  len:=#s;if offset<0 or (offset pretend SingleInteger)>len then error "BInt compatibility: invalid scan position";
  (first,i,hasDigits?):=decimalPrefix(s,(offset pretend SingleInteger)+1,len)$NumberSyntax;
  if not hasDigits? then return (fromSigned(0@Int)$IntegerCore,(i-1) pretend Int);
  -- Underscores/radix syntax stop legacy decimal ScanBInt. The already validated
  -- scanner receives the bounded token and performs all numeric conversion.
  token:=substring(s,first,i-first);
  (scan(token)$NewInteger pretend BValue,(i-1) pretend Int);
 }
 fromLiteral(s:String):BValue==scan(s)$NewInteger pretend BValue;
 formatDecimal(x:BValue):String==format(x,10@SingleInteger)$IntegerCore;
 dispose!(x:BValue):()==();
}

---- new-integer.as: Small inlineable ordinary-map facades over the common
---- out-of-line core.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Small inlineable ordinary-map facades over the common out-of-line core.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/integer-rep.as"
#library BigCore "integer-core.ao"
#library BigFunctions "integer-functions.ao"
import from BigCore,BigFunctions;
BigInterface ==> Order with {
 +++ Canonical immediate zero and one.
 0:%; 1:%;
 +++ Exact native conversions; Natural rejects negative signed input.
 coerce:(value:Int)->%; coerce:(value:Nat)->%;
 +++ Legacy native-domain conversions retained during source migration.
 coerce:(value:SInt)->%; coerce:(value:SNat)->%;
 +++ Checked native retractions; reject out-of-range values.
 toInt:(value:%)->Int; toNat:(value:%)->Nat;
 +++ Legacy native-domain retractions. No implicit conversion is introduced.
 toSInt:(value:%)->SInt; toSNat:(value:%)->SNat;
 +++ Aldor integer literals use the ordinary compiler literal ABI.
 integer:(text:Literal)->%;
 +++ Magnitude/sign predicates and signed comparison (-1,0,1).
 zero?:(x:%)->Boolean; one?:(x:%)->Boolean;
 positive?:(x:%)->Boolean; negative?:(x:%)->Boolean;
 even?:(x:%)->Boolean; odd?:(x:%)->Boolean;
 +++ Multiplicative unit: exactly +/-1 in Integer and 1 in Natural.
 unit?:(x:%)->Boolean;
 sgn:(x:%)->Int; compare:(x:%,y:%)->Int;
 +++ Compatibility spelling and result domain; use sgn in new code.
 sign:(x:%)->SInt;
 =:(x:%,y:%)->Boolean; ~=:(x:%,y:%)->Boolean;
 <:(x:%,y:%)->Boolean; <=:(x:%,y:%)->Boolean;
 >:(x:%,y:%)->Boolean; >=:(x:%,y:%)->Boolean;
 +++ Exact arithmetic. Natural subtraction requires x>=y.
 +:(x:%)->%; +:(x:%,y:%)->%; -:(x:%,y:%)->%; *:(x:%,y:%)->%;
    +++ Ordered folds; empty sum/product are 0/1, singleton is unchanged.
    +: Tuple % -> %;
    *: Tuple % -> %;
 +++ Divide by a positive arithmetic digit. Truncate quotient towards zero;
 +++ remainder has the dividend's sign and magnitude less than divisor.
 divide:(x:%,divisor:Digit)->(quotient:%,remainder:%);
 quo:(x:%,divisor:Digit)->%; rem:(x:%,divisor:Digit)->%;
 +++ Truncating signed division: x=q*y+r, abs(r)<abs(y), r has x's sign.
 +++ Require y~=0. divide computes both results in one division.
 quo:(x:%,y:%)->%;rem:(x:%,y:%)->%;
 divide:(x:%,y:%)->(quotient:%,remainder:%);
 +++ Euclidean modulus 0<=result<abs(y), including negative divisors.
 +++ For y>0 this extends historical AxlLib mod (which assumed y>0).
 mod:(x:%,y:%)->%;
 +++ Nonnegative Euclidean gcd; gcd(0,0)=0. Published inputs are preserved.
 gcd:(x:%,y:%)->%;
 +++ Magnitude bit length and radix-2^width digit. Require width in 1..64.
 +++ Position counts radix digits from zero; it is not an absolute storage index.
 bitLength:(x:%)->Nat; radixDigit:(x:%,position:Index,width:Nat)->Digit;
 +++ Return count bits of abs(x) starting at bit first, zero extended. count=0
 +++ gives0; allow count equal to the Nat width W. Error "Integer: bit count
 +++ exceeds native width" for count>W. No allocation or intermediate Integer;
 +++ at most two native digits read. No first+count overflow or full-width shift.
 bits:(x:%,first:Nat,count:Nat)->(value:Nat);
 +++ Shift unsigned magnitude, preserving sign. Downward shifts truncate towards
 +++ zero, matching historical Integer shift; they are not arithmetic right shifts.
 shiftUp:(x:%,count:Nat)->%; shiftDown:(x:%,count:Nat)->%;
 +++ Signed displacement: positive shifts up, negative shifts down.
 shift:(x:%,count:Int)->%;
 +++ Convert the magnitude to unsigned digits in the ACTUAL supplied radix.
 +++ Radix zero means 2^W; radix one is invalid. Digits are least significant
 +++ first, each<radix (any Nat for radix zero). Zero exports a single zero.
 +++ Return exact logical array length, preserve x; use sign(x) separately.
 +++ Grouping an external base into powers is the CALLER'S responsibility.
 +++ Errors "Invalid radix base", "Radix conversion size overflow".
 toDdigits:(x:%,radix:Nat)->(digits:NewArray(Nat));
 +++ Construct a nonnegative number from unsigned LSF digits in the ACTUAL
 +++ supplied radix. Zero radix means 2^W; one is invalid. Require each digit
 +++ <radix, except radix zero accepts every Nat. Empty/high-zero input accepted.
 +++ Preserve digits; validate before result/workspace allocation. Errors
 +++ "Invalid radix base", "Invalid radix digit", "Radix conversion size overflow".
 fromDigits:(radix:Nat,digits:NewArray(Nat))->%;
 +++ Exact exponentiation by squaring. Require exponent>=0; 0^0=1.
 +++ Error "Integer: negative exponent" otherwise. Preserve operands.
 ^:(x:%,exponent:%)->%;
 +++ Native-count exponentiation, with the same nonnegative exponent semantics.
 +++ A distinct spelling keeps x^10 unambiguous when Nat is also imported.
 power:(x:%,exponent:Nat)->%;
 +++ Nonnegative modular power in [0,abs(modulus)). Require exponent>=0 and
 +++ modulus~=0. Errors "Integer: negative exponent", "Integer: zero modulus".
 powMod:(x:%,exponent:%,modulus:%)->%;
 +++ Multiplicative inverse in [0,abs(modulus)); modulus=1 gives zero.
 +++ Errors "Integer: zero modulus", "Integer: inverse does not exist".
 invMod:(x:%,modulus:%)->%;
 +++ Nonnegative lcm; lcm(0,x)=0, including x=0. Preserve operands.
 lcm:(x:%,y:%)->%;
 +++ x divides y; zero divides exactly zero.
 divides?:(x:%,y:%)->Boolean;
 +++ Exact quotient; y~=0 and rem(x,y)=0 required. Errors
 +++ "Integer: division by zero", "Integer: inexact quotient".
 exactQuotient:(x:%,y:%)->%;
 +++ Floor square root and root/remainder; require x>=0. Error
 +++ "Integer: even root of negative value". x=q*q+r, 0<=r<2*q+1.
 sqrt:(x:%)->%; sqrtRem:(x:%)->(root:%,remainder:%);
 +++ Floor real degree-th root, with exactness flag (historical result order).
 +++ Require degree>0; negative x requires odd degree. Errors
 +++ "Integer: zero root degree", "Integer: even root of negative value".
 +++ root^degree<=x<(root+1)^degree, including negative odd roots.
 nthRoot:(x:%,degree:Nat)->(exact?:Boolean,root:%);
 +++ Same floor root plus nonnegative remainder x-root^degree.
 rootRem:(x:%,degree:Nat)->(root:%,remainder:%);
 +++ x! for nonnegative x, including 0!=1. Error "Integer: negative factorial".
 factorial:(x:%)->%;
 +++ Successor, predecessor (Natural requires x>0), and order selection.
 next:(x:%)->%; prev:(x:%)->%; min:(x:%,y:%)->%; max:(x:%,y:%)->%;
 +++ Magnitude length in bits, as a native count. Zero has length zero.
 length:(x:%)->Nat;
 +++ Infinite two's-complement bit inspection/update; positions are nonnegative.
 +++ Negative Integer values have infinitely many high one bits. Preserve x.
 bit?:(x:%,position:Nat)->Boolean;
 set:(x:%,position:Nat)->%; clear:(x:%,position:Nat)->%;
 +++ Infinite two's-complement boolean operations; also closed on Natural.
 /\:(x:%,y:%)->%; \/:(x:%,y:%)->%; xor:(x:%,y:%)->%;
 +++ Floor division by 2^count. Existing shiftDown still truncates towards zero.
 arithmeticShiftDown:(x:%,count:Nat)->%;
 +++ A representation-independent nonnegative 30-bit value hash.
 hash:(x:%)->SingleInteger;
 +++ Canonical serialization: separate sign and little-endian magnitude octets
 +++ stored as Nat values in 0..255; zero is (false,[0]). Preserve x.
 serialize:(x:%)->(negative?:Boolean,octets:NewArray(Nat));
 +++ Decode sign and octets; high zero octets and empty zero are accepted.
 +++ Errors "Invalid radix digit" for octets>255, "Radix conversion size overflow"
 +++ for unrepresentable storage, or "Natural: negative conversion".
 deserialize:(negative?:Boolean,octets:NewArray(Nat))->%;
 +++ Reentrant Aldor integer scanning; positions are 1-based and next is exclusive.
 +++ String-only scan requires complete consumption. Natural rejects negative nonzero.
 scan:(text:String)->%; scan:(text:String,position:SingleInteger)->(value:%,next:SingleInteger);
 +++ Aldor integer formatting in radix 2..36; decimal by default. Preserve operand.
 format:(x:%)->String; format:(x:%,radix:SingleInteger)->String;
 +++ Forward-only emission in Aldor radix 2..36, with no temporary String per
 +++ group or complete formatted String. Preserve x; use the same radix prefixes.
 write!:(stream:TextWriter,x:%,radix:SingleInteger)->();
 <<:(stream:TextWriter,x:%)->TextWriter;
}
BigBody(natural?,EXTRA) ==> {
 Rep==Box$MachineNew;
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,String,TextWriter;
 import {test:Bool$MachineNew->Boolean;} from MachineNew;
 inline from Nat,Int,Index,Digit;
 Core ==> IntegerCore;
 -- Resolve the out-of-line method values once. Assigned private map bindings
 -- preserve the call boundary even when a core constructor becomes small.
 -- There is no adapter call or per-operation domain construction.
 local promoteWord:Int->BValue := promoteSigned$IntegerCore;
 local promoteDouble:(Nat,Nat)->BValue := promoteProduct$IntegerCore;
 local generalBits:(BValue,Nat,Nat)->Nat := bits$IntegerCore;
 local generalSum:(BValue,BValue,Boolean,Boolean)->BValue := sum$IntegerCore;
 local generalProduct:(BValue,BValue)->BValue := product$IntegerCore;
 local generalCompare:(BValue,BValue)->Int := compare$IntegerCore;
 local generalQuotient:(BValue,BValue)->BValue := quotient$IntegerCore;
 local generalRemainder:(BValue,BValue)->BValue := remainder$IntegerCore;
 local generalModulus:(BValue,BValue)->BValue := modulus$IntegerCore;
 local generalDivide:(BValue,BValue)->(BValue,BValue) := divide$IntegerCore;
 local generalPower:(BValue,BValue)->BValue := power$IntegerFunctions;
 local generalPowMod:(BValue,BValue,BValue)->BValue := powMod$IntegerFunctions;
 local generalInverse:(BValue,BValue)->BValue := invMod$IntegerFunctions;
 local generalRoot:(BValue,Nat)->(BValue,Boolean) := root$IntegerFunctions;
 local generalRootRem:(BValue,Nat)->(BValue,BValue,Boolean) := rootRem$IntegerFunctions;

 minusOne ==> (IntW__Sub(IntW__Zero(),IntW__One()) pretend Int);
 local small?(x:%):Boolean==IsBoxIData(rep x) pretend Boolean;
 local value(x:%):Int==UnboxIData(rep x) pretend Int;
 local fromWord(x:Int):%=={
  (b,ok):=TryBoxIData(x pretend BWord);
  if ok then per b else per (promoteWord(x));
 }
 local fromProduct(hi:Nat,lo:Nat):%=={
  extension:=if IntW__IsNeg(lo pretend BIntW) pretend Bool$MachineNew then NatW__MaxVal() else NatW__Zero();
  if NatW__EQ(hi pretend BNat,extension) pretend Bool$MachineNew then {
   (b,ok):=TryBoxIData(lo pretend BWord);if ok then return per b;
  }
  per (promoteDouble(hi,lo));
 }
 0:%==fromWord(0@Int);1:%==fromWord(1@Int);sample:%==0;
 coerce(x:Int):%=={
  if natural? and x<0 then error "Natural: negative conversion";
  fromWord x;
 }
 coerce(x:Nat):%=={
  if x<=((max$Int)@Int pretend Nat) then return fromWord(x pretend Int);
  per (fromUnsigned(x)$Core);
 }
 -- The legacy domains still have full native primitive representations.
 -- Explicit bridges preserve their nominal identities and all native bits.
 coerce(x:SInt):%==coerce(box(raw(x)$SInt)$Int)@%;
 coerce(x:SNat):%==coerce(box(raw(x)$SNat)$Nat)@%;
 toInt(x:%):Int==if small? x then value x else toSigned(rep x)$Core;
 toNat(x:%):Nat==toUnsigned(rep x)$Core;
 toSInt(x:%):SInt==box(raw(toInt x)$Int)$SInt;
 toSNat(x:%):SNat==box(raw(toNat x)$Nat)$SNat;
 zero?(x:%):Boolean==small?(x) and value(x)=0;
 one?(x:%):Boolean==small?(x) and value(x)=1;
 negative?(x:%):Boolean==if natural? then false else if small? x then value(x)<0 else negative?(rep x)$Core;
 positive?(x:%):Boolean==not zero?(x) and not negative?(x);
 odd?(x:%):Boolean==radixDigit(rep x,0@Index,1@Nat)$Core~=0@Digit;
 even?(x:%):Boolean==not odd? x;
 unit?(x:%):Boolean==if small? x then value(x)=1 or value(x)=minusOne else false;
 sgn(x:%):Int==if zero? x then 0 else if negative? x then minusOne else 1;
 sign(x:%):SInt==box(raw(sgn x)$Int)$SInt;
 compare(x:%,y:%):Int=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {a:=value x;b:=value y;return (if a<b then minusOne else if a>b then 1 else 0);}
  generalCompare(rep x,rep y);
 }
 (x:%)=(y:%):Boolean==compare(x,y)=0;
 (x:%)~=(y:%):Boolean==compare(x,y)~=0;
 (x:%)<(y:%):Boolean==compare(x,y)<0;
 (x:%)<=(y:%):Boolean==compare(x,y)<=0;
 (x:%)>(y:%):Boolean==compare(x,y)>0;
 (x:%)>=(y:%):Boolean==compare(x,y)>=0;
 +(x:%):%==x;
    +(xs: Tuple %): % == {
        import from Tuple %;
        n: SingleInteger := length xs;
        if n = 0 then return 0;
        result: % := element(xs, 1);
        for i in 2..n repeat result := result + element(xs, i);
        result;
    }
    (*)(xs: Tuple %): % == {
        import from Tuple %;
        n: SingleInteger := length xs;
        if n = 0 then return 1;
        result: % := element(xs, 1);
        for i in 2..n repeat result := result*element(xs, i);
        result;
    }
 (x:%)+(y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then return fromWord(IntW__Add(value(x) pretend BIntW,value(y) pretend BIntW) pretend Int);
  per (generalSum(rep x,rep y,false,false));
 }
 (x:%)-(y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   a:=value x;b:=value y;if natural? and a<b then error "Natural: negative difference";
   return fromWord(IntW__Sub(a pretend BIntW,b pretend BIntW) pretend Int);
  }
  per (generalSum(rep x,rep y,true,natural?));
 }
 (x:%)*(y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   a:=value x;b:=value y;(low,high):=Chain64__MulLoHI(a pretend BBits,b pretend BBits);
   hi:=high pretend Nat;
   if not natural? then {
    if IntW__IsNeg(a pretend BIntW) pretend Bool$MachineNew then hi:=NatW__Sub(hi pretend BNat,b pretend BNat) pretend Nat;
    if IntW__IsNeg(b pretend BIntW) pretend Bool$MachineNew then hi:=NatW__Sub(hi pretend BNat,a pretend BNat) pretend Nat;
   }
   return fromProduct(hi,low pretend Nat);
  }
  per (generalProduct(rep x,rep y));
 }
 divide(x:%,d:Digit):(%,%)=={(q,r):=divide(rep x,d)$Core;(per q,per r);}
 (x:%) quo (d:Digit):%=={(q,r):=quotientRemainder(rep x,d)$Core;per q;}
 (x:%) rem (d:Digit):%==per (remainder(rep x,d)$Core);
 (x:%) quo (y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   if zero? y then error "Integer: division by zero";
   return fromWord(IntW__Quo(value(x) pretend BIntW,value(y) pretend BIntW) pretend Int);
  }
  per (generalQuotient(rep x,rep y));
 }
 (x:%) rem (y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   if zero? y then error "Integer: division by zero";
   return fromWord(IntW__Rem(value(x) pretend BIntW,value(y) pretend BIntW) pretend Int);
  }
  per (generalRemainder(rep x,rep y));
 }
 divide(x:%,y:%):(%,%)=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   if zero? y then error "Integer: division by zero";
   (nativeQ,nativeR):=IntW__Div(value(x) pretend BIntW,value(y) pretend BIntW);
   return (fromWord(nativeQ pretend Int),fromWord(nativeR pretend Int));
  }
  (q,r):=generalDivide(rep x,rep y);(per q,per r);
 }
 (x:%) mod (y:%):%=={
  if BoolAnd(IsBoxIData(rep x),IsBoxIData(rep y)) then {
   if zero? y then error "Integer: division by zero";
   return fromWord(IntW__Mod(value(x) pretend BIntW,value(y) pretend BIntW) pretend Int);
  }
  per (generalModulus(rep x,rep y));
 }
 gcd(x:%,y:%):%==per (gcd(rep x,rep y)$Core);
 bitLength(x:%):Nat==bitLength(rep x)$Core;
 bits(x:%,first:Nat,count:Nat):Nat=={
  w:Nat:=NativeWordWidth;
  if count>w then error "Integer: bit count exceeds native width";
  if count=0 then return 0;
  if small? x then {
   if first>=w then return 0;
   signedWord:=value x;u:Nat:=signedWord pretend Nat;
   if signedWord<0 then u:=0@Nat-u;
   return NativeWordFragment(u,first,count,w);
  }
  generalBits(rep x,first,count);
 }
 radixDigit(x:%,p:Index,w:Nat):Digit==radixDigit(rep x,p,w)$Core;
 shiftUp(x:%,k:Nat):%==per (shiftUp(rep x,k)$Core);
 shiftDown(x:%,k:Nat):%==per (shiftDown(rep x,k)$Core);
 shift(x:%,k:Int):%==if k>=0 then shiftUp(x,k pretend Nat) else shiftDown(x,0@Nat-(k pretend Nat));
 toDdigits(x:%,b:Nat):NewArray(Nat)==toDdigits(rep x,b)$Core;
 fromDigits(b:Nat,a:NewArray(Nat)):%==per(fromDigits(b,a,false)$Core);
 (x:%)^(e:%):%=={
  if small? e then {
   n:=value e;if n=0 then return 1;if n=1 then return x;
   if n=(2@SingleInteger pretend Int) then return x*x;
  }
  per generalPower(rep x,rep e);
 }
 power(x:%,e:Nat):%=={
  if e=0 then return 1;if e=1 then return x;
  if e=(2@SingleInteger pretend Nat) then return x*x;
  per generalPower(rep x,fromUnsigned(e)$Core);
 }
 powMod(x:%,e:%,m:%):%==per generalPowMod(rep x,rep e,rep m);
 invMod(x:%,m:%):%==per generalInverse(rep x,rep m);
 lcm(x:%,y:%):%==per(lcm(rep x,rep y)$IntegerFunctions);
 divides?(x:%,y:%):Boolean==divides?(rep x,rep y)$IntegerFunctions;
 exactQuotient(x:%,y:%):%==per(exactQuotient(rep x,rep y)$IntegerFunctions);
 sqrt(x:%):%=={(q,exact?):=generalRoot(rep x,2@SingleInteger pretend Nat);per q;}
 sqrtRem(x:%):(%,%)=={(q,r,exact?):=generalRootRem(rep x,2@SingleInteger pretend Nat);(per q,per r);}
 nthRoot(x:%,k:Nat):(Boolean,%)=={(q,exact?):=generalRoot(rep x,k);(exact?,per q);}
 rootRem(x:%,k:Nat):(%,%)=={(q,r,exact?):=generalRootRem(rep x,k);(per q,per r);}
 factorial(x:%):%==per(factorial(rep x)$IntegerFunctions);
 next(x:%):%==x+1;prev(x:%):%==x-1;
 min(x:%,y:%):%==if x<y then x else y;
 max(x:%,y:%):%==if x>y then x else y;
 length(x:%):Nat==bitLength x;
 bit?(x:%,p:Nat):Boolean==bit?(rep x,p)$Core;
 set(x:%,p:Nat):%==per(withBit(rep x,p,true)$Core);
 clear(x:%,p:Nat):%==per(withBit(rep x,p,false)$Core);
 (x:%)/\(y:%):%==per(booleanOperation(rep x,rep y,0@Nat)$Core);
 (x:%)\/(y:%):%==per(booleanOperation(rep x,rep y,1@Nat)$Core);
 xor(x:%,y:%):%==per(booleanOperation(rep x,rep y,2@SingleInteger pretend Nat)$Core);
 arithmeticShiftDown(x:%,k:Nat):%==per(arithmeticShiftDown(rep x,k)$IntegerFunctions);
 hash(x:%):SingleInteger==hash(rep x)$Core;
 serialize(x:%):(Boolean,NewArray(Nat))==serialize(rep x)$Core;
 deserialize(neg:Boolean,a:NewArray(Nat)):%=={
  import from NewArray(Nat);inline from NewArray(Nat);
  nonzero:Boolean:=false;i:Nat:=0;
  while i<length a repeat {
   v:=elt(a,coerce(i)$Index);
   if v>=(256@SingleInteger pretend Nat) then error "Invalid radix digit";
   if v~=0@Nat then nonzero:=true;i:=i+1;
  }
  if natural? and neg and nonzero then error "Natural: negative conversion";
  per(fromDigits(256@SingleInteger pretend Nat,a,neg)$Core);
 }
 scan(s:String,p:SingleInteger):(%,SingleInteger)=={(b,n):=scan(s,p,natural?)$Core;(per b,n);}
 scan(s:String):%=={(b:%,n:SingleInteger):=scan(s,1);if n~=#s+1 then error "Integer: unconsumed input";b;}
 integer(l:Literal):%==scan(string(l)$String);
 format(x:%):String==format(rep x,10)$Core;
 format(x:%,r:SingleInteger):String==format(rep x,r)$Core;
 write!(stream:TextWriter,x:%,r:SingleInteger):()==writeTo(stream,rep x,r)$Core;
 (stream:TextWriter)<<(x:%):TextWriter=={writeTo(stream,rep x,10)$Core;stream;}
 EXTRA;
}
SignedBig ==> {
 -(x:%):%==if small? x then fromWord(-value x) else per (negate(rep x)$IntegerCore);
 abs(x:%):%==if negative? x then -x else x;
 extendedGcd(x:%,y:%):(%,%,%)=={
  (g,s,t):=extendedGcd(rep x,rep y)$IntegerFunctions;(per g,per s,per t);
 }
 ~(x:%):%==(-x)-1;
 fromDigits(neg:Boolean,b:Nat,a:NewArray(Nat)):%==per(fromDigits(b,a,neg)$IntegerCore);
}
NewInteger:Join(BigInterface,Logic) with {
 +++ Exact sign change; canonical zero is preserved.
 -:(x:%)->%;
 +++ Nonnegative magnitude, sharing an already nonnegative immutable value.
 abs:(x:%)->%;
 +++ Nonnegative g and signed coefficients with g=s*x+t*y=gcd(x,y).
 +++ Return (0,0,0) when both arguments are zero. Preserve operands.
 extendedGcd:(x:%,y:%)->(g:%,s:%,t:%);
 +++ Infinite two's-complement complement: ~x=-1-x.
 ~:(x:%)->%;
 +++ Signed construction from unsigned LSF digits. Zero radix means 2^W.
 +++ Errors/preallocation validation: "Invalid radix base", "Invalid radix digit",
 +++ "Radix conversion size overflow", as for the nonnegative constructor.
 +++ Zero is always canonical, even if negative? is true.
 fromDigits:(negative?:Boolean,radix:Nat,digits:NewArray(Nat))->%;
}==add BigBody(false,SignedBig);
NaturalBig ==> {
 coerce(x:NewInteger):%=={
  if negative?(x)$NewInteger then error "Natural: negative conversion";
  x pretend %;
 }
 coerce(x:%):NewInteger==x pretend NewInteger;
 extendedGcd(x:%,y:%):(%,NewInteger,NewInteger)=={
  (g,s,t):=extendedGcd(rep x,rep y)$IntegerFunctions;
  (per g,s pretend NewInteger,t pretend NewInteger);
 }
}
NewNatural:BigInterface with {
 +++ Exact storage-sharing conversion to Integer.
 coerce:(x:%)->NewInteger;
 +++ Require nonnegative Integer; share immutable compatible storage.
 coerce:(x:NewInteger)->%;
 +++ Nonnegative g and signed Integer coefficients: g=s*x+t*y=gcd(x,y).
 +++ Return (0,0,0) when both arguments are zero. Preserve operands.
 extendedGcd:(x:%,y:%)->(g:%,s:NewInteger,t:NewInteger);
}==add BigBody(true,NaturalBig);

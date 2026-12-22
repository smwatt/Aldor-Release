---- integer-functions.as: Substantial mathematical operations; public
---- arithmetic facades stay small.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Substantial mathematical operations; public arithmetic facades stay small.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/integer-rep.as"
#library BigCore "integer-core.ao"
import from BigCore;
+++ Shared immutable mathematical operations over the common Integer/Natural Box.
+++ These are out-of-line implementations, not an additional numeric domain.
IntegerFunctions:with {
 +++ x^exponent by squaring; 0^0=1. Error "Integer: negative exponent".
 power:(x:BValue,exponent:BValue)->BValue;
 +++ x^exponent mod abs(modulus), in [0,abs(modulus)). Require exponent>=0
 +++ and modulus~=0; errors "Integer: negative exponent" or "Integer: zero modulus".
 powMod:(x:BValue,exponent:BValue,modulus:BValue)->BValue;
 +++ Return nonnegative g and signed s,t with g=gcd(x,y)=s*x+t*y.
 +++ For x=y=0 return (0,0,0). Preserve published operands.
 extendedGcd:(x:BValue,y:BValue)->(g:BValue,s:BValue,t:BValue);
 +++ Inverse in [0,abs(modulus)); require modulus~=0 and gcd(x,modulus)=1.
 +++ Errors "Integer: zero modulus", "Integer: inverse does not exist".
 invMod:(x:BValue,modulus:BValue)->BValue;
 +++ Floor real degree-th root. Require degree>0 and either x>=0 or odd degree.
 +++ Return q,r,exact with x=q^degree+r, q^degree<=x<(q+1)^degree, r>=0.
 +++ Errors "Integer: zero root degree", "Integer: even root of negative value".
 +++ Newton iteration starts above the root and decreases to its floor.
 rootRem:(x:BValue,degree:Nat)->(root:BValue,remainder:BValue,exact?:Boolean);
 +++ Same root/exactness contract, without constructing an unused remainder.
 root:(x:BValue,degree:Nat)->(root:BValue,exact?:Boolean);
 +++ Nonnegative lcm, including lcm(0,0)=0. Divide before multiplying.
 lcm:(x:BValue,y:BValue)->BValue;
 +++ True iff x divides y, with 0 dividing exactly 0.
 divides?:(x:BValue,y:BValue)->Boolean;
 +++ Exact quotient. Error "Integer: inexact quotient" if remainder~=0.
 exactQuotient:(x:BValue,y:BValue)->BValue;
 +++ x!; require x>=0. Error "Integer: negative factorial".
 factorial:(x:BValue)->BValue;
 +++ Floor division by 2^count, in contrast to magnitude shiftDown's truncation.
 arithmeticShiftDown:(x:BValue,count:Nat)->BValue;
}==add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,IntegerCore;
 inline from Nat,Int,Index,Digit;
 local zeroValue:BValue==fromSigned(0@Int);
 local oneValue:BValue==fromSigned(1@Int);
 local zero?(x:BValue):Boolean==compare(x,zeroValue)=0;
 local one?(x:BValue):Boolean==compare(x,oneValue)=0;
 local plus(x:BValue,y:BValue):BValue==sum(x,y,false);
 local minus(x:BValue,y:BValue):BValue==sum(x,y,true);
 local absValue(x:BValue):BValue==if negative? x then negate x else x;
 local exponentBit?(x:BValue,i:Nat):Boolean==radixDigit(x,coerce(i)$Index,1@Nat)~=0@Digit;
 power(x:BValue,e:BValue):BValue=={
  if negative? e then error "Integer: negative exponent";
  if zero? e then return oneValue;
  if zero? x or one? x then return x;
  n:=bitLength e;out:=x;n:=n-1;
  while n>0 repeat {n:=n-1;out:=product(out,out);if exponentBit?(e,n) then out:=product(out,x);}out;
 }
 powMod(x:BValue,e:BValue,m:BValue):BValue=={
  if negative? e then error "Integer: negative exponent";
  if zero? m then error "Integer: zero modulus";
  m:=absValue m;x:=modulus(x,m);out:=modulus(oneValue,m);n:=bitLength e;
  while n>0 repeat {n:=n-1;out:=modulus(product(out,out),m);if exponentBit?(e,n) then out:=modulus(product(out,x),m);}out;
 }
 extendedGcd(x:BValue,y:BValue):(BValue,BValue,BValue)=={
  if zero? x and zero? y then return(zeroValue,zeroValue,zeroValue);
  a:=x;b:=y;s:=oneValue;ss:=zeroValue;t:=zeroValue;tt:=oneValue;
  while not zero? b repeat {
   (q,r):=divide(a,b);a:=b;b:=r;
   ns:=minus(s,product(q,ss));s:=ss;ss:=ns;
   nt:=minus(t,product(q,tt));t:=tt;tt:=nt;
  }
  if negative? a then (negate a,negate s,negate t) else (a,s,t);
 }
 invMod(x:BValue,m:BValue):BValue=={
  if zero? m then error "Integer: zero modulus";
  (g,s,t):=extendedGcd(x,m);
  if not one? g then error "Integer: inverse does not exist";
  modulus(s,m);
 }
 root(x:BValue,k:Nat):(BValue,Boolean)=={
  if k=0 then error "Integer: zero root degree";
  neg:=negative? x;
  if neg and k rem (2@SingleInteger pretend Nat)=0 then error "Integer: even root of negative value";
  if k=1 or zero? x then return(x,true);
  v:=absValue x;h:=bitLength v;
  if k>=h then {
   exact?:Boolean:=one? v;
   return(if neg then (if exact? then negate(oneValue) else negate(fromSigned(2@SingleInteger pretend Int))) else oneValue,exact?);
  }
  q:=oneValue;
  if k<h then {
   upper:=h quo k+(if h rem k=0 then 0@Nat else 1@Nat);
   q:=shiftUp(oneValue,upper);km1:=fromUnsigned(k-1);degree:=fromUnsigned k;
   repeat {
    divisor:=power(q,km1);
    next:=quotient(plus(product(km1,q),quotient(v,divisor)),degree);
    if compare(next,q)>=0 then break;q:=next;
   }
  }
  kp:=fromUnsigned k;value:=power(q,kp);exact?:Boolean:=compare(value,v)=0;
  if neg then {q:=negate q;if not exact? then q:=minus(q,oneValue);}
  (q,exact?);
 }
 rootRem(x:BValue,k:Nat):(BValue,BValue,Boolean)=={
  (q,exact?):=root(x,k);
  (q,if exact? then zeroValue else minus(x,power(q,fromUnsigned k)),exact?);
 }
 lcm(x:BValue,y:BValue):BValue=={
  if zero? x or zero? y then return zeroValue;
  absValue product(quotient(x,gcd(x,y)),y);
 }
 divides?(x:BValue,y:BValue):Boolean==if zero? x then zero? y else zero? remainder(y,x);
 exactQuotient(x:BValue,y:BValue):BValue=={
  (q,r):=divide(x,y);if not zero? r then error "Integer: inexact quotient";q;
 }
 factorial(x:BValue):BValue=={
  if negative? x then error "Integer: negative factorial";
  out:=oneValue;i:=oneValue;
  while compare(i,x)<=0 repeat {out:=product(out,i);i:=plus(i,oneValue);}out;
 }
 arithmeticShiftDown(x:BValue,k:Nat):BValue=={
  q:=shiftDown(x,k);
  if negative? x and compare(shiftUp(q,k),x)~=0 then minus(q,oneValue) else q;
 }
}

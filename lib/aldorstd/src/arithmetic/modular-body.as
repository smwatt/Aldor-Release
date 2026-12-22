---- modular-body.as: Shared generic field implementation; no prime-specific
---- arithmetic.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Shared generic field implementation; no prime-specific arithmetic.
ModBody(BARRETT?,MONT?,MODULUS,WIDTH) ==> ModConfiguredBody(BARRETT?,MONT?,MODULUS,WIDTH,false,0@Nat,0@Nat);
-- Optional, independently verified data for a statically configured field.
-- When STATICDATA? and MONT?, require p*INVERSE=-1 mod 2^bits and
-- RSQUARED=2^(2*bits) mod p. These are field parameters, not new formulas.
-- Runtime-parameter domains retain their once-computed cached values.
ModConfiguredBody(BARRETT?,MONT?,MODULUS,WIDTH,STATICDATA?,INVERSE,RSQUARED) ==> add {
 -- Keep static configurations visible as expressions to the inliner. Turning
 -- these into environment fields hides the constant modulus/width from native
 -- optimization. Runtime-parameter constructors retain their ordinary values.
 p ==> MODULUS;
 bits ==> WIDTH;
 Rep==Nat;
 import from Nat,Int,Boolean,SingleInteger;
 inline from Nat,Int;
 Bits ==> Bits64$MachineNew;
 import {
  Chain64__MulLoHI:(Bits,Bits)->(Bits,Bits);
  Chain64__DivStep:(Bits,Bits,Bits)->(Bits,Bits);
  Bits64__And:(Bits,Bits)->Bits;
  Bits64__ShR:(Bits,NatW$MachineNew)->Bits;
 } from Builtin;
 local half:Nat==4294967296@SingleInteger pretend Nat;
 local mask32:Nat==4294967295@SingleInteger pretend Nat;
 local one:Nat==1;
 if p<3 or (p rem (one+one))=0 or (bits~=(32@SingleInteger pretend Nat) and bits~=(64@SingleInteger pretend Nat)) or (bits=(32@SingleInteger pretend Nat) and p>mask32) then error "ModularArithmetic: invalid parameters";
 local low32(x:Nat):Nat==Bits64__And(x pretend Bits,mask32 pretend Bits) pretend Nat;
 local high32(x:Nat):Nat==Bits64__ShR(x pretend Bits,32@SingleInteger pretend NatW$MachineNew) pretend Nat;
 local ordinary(a:Nat,b:Nat):Nat=={
  if bits=(32@SingleInteger pretend Nat) then return (a*b) rem p;
  (lo,hi):=Chain64__MulLoHI(a pretend Bits,b pretend Bits);
  (ordinaryQ,ordinaryR):=Chain64__DivStep(lo,hi,p pretend Bits);ordinaryR pretend Nat;
 }
 -- floor(2^128/p): p is odd, so dividing 2^128-1 gives the same quotient.
 local muHigh:Nat==if BARRETT? and bits=64 then (max@Nat) quo p else 0;
 local muLow:Nat=={
  if not BARRETT? then 0;
  else if bits=(32@SingleInteger pretend Nat) then (max@Nat) quo p;
  else {
   remainderMu:Nat:=(max@Nat) rem p;
   (quotientMu,ignoredMu):=Chain64__DivStep(max@Nat pretend Bits,remainderMu pretend Bits,p pretend Bits);quotientMu pretend Nat;
  }
 }
 local barrett(a:Nat,b:Nat):Nat=={
  if bits=(32@SingleInteger pretend Nat) then {
   t32:=a*b;(ignored32,quotient32):=Chain64__MulLoHI(t32 pretend Bits,muLow pretend Bits);
   remainder32:=t32-(quotient32 pretend Nat)*p;if remainder32>=p then remainder32:=remainder32-p;remainder32;
  }
  else {
   (tl,th):=Chain64__MulLoHI(a pretend Bits,b pretend Bits);
   (al,ah):=Chain64__MulLoHI(tl,muLow pretend Bits);
   (bl,bh):=Chain64__MulLoHI(th,muLow pretend Bits);
   (cl,ch):=Chain64__MulLoHI(tl,muHigh pretend Bits);
   (dl,dh):=Chain64__MulLoHI(th,muHigh pretend Bits);
   s:Nat:=(ah pretend Nat)+(bl pretend Nat);carry:Nat:=if s<(ah pretend Nat) then 1 else 0;
   sumWord:=s+(cl pretend Nat);if sumWord<s then carry:=carry+1;
   qWord:Nat:=(bh pretend Nat)+(ch pretend Nat)+(dl pretend Nat)+carry;
   (ql,qh):=Chain64__MulLoHI(qWord pretend Bits,p pretend Bits);
   rLow:Nat:=(tl pretend Nat)-(ql pretend Nat);
   borrow:Nat:=if (tl pretend Nat)<(ql pretend Nat) then 1 else 0;
   rHigh:Nat:=(th pretend Nat)-(qh pretend Nat)-borrow;
   if rHigh~=0 or rLow>=p then rLow:=rLow-p;rLow;
  }
 }
 local computedNegativeInverse:Nat=={
  if STATICDATA? or not MONT? then 0;
  else {
   v:Nat:=1;i:SingleInteger:=0;
   while i<6 repeat {v:=v*((one+one)-p*v);i:=i+1;}
   0@Nat-v;
  }
 }
 negativeInverse ==> (if STATICDATA? then INVERSE else computedNegativeInverse);
 local montgomery(a:Nat,b:Nat):Nat=={
  if bits=(32@SingleInteger pretend Nat) then {
   t:=a*b;m:=low32(t*negativeInverse);mp:=m*p;s:=t+mp;
   u:=high32(s);if s<t then u:=u+half;
   if u>=p then u:=u-p;u;
  }
  else {
   (tl,th):=Chain64__MulLoHI(a pretend Bits,b pretend Bits);
   m:Nat:=(tl pretend Nat)*negativeInverse;
   (ml,mh):=Chain64__MulLoHI(m pretend Bits,p pretend Bits);
   s:Nat:=(th pretend Nat)+(mh pretend Nat);overflow?:Boolean:=s<(th pretend Nat);
   u:=s+(if (tl pretend Nat)=0 then 0@Nat else 1@Nat);
   overflow?:=overflow? or u<s;
   if overflow? or u>=p then u:=u-p;u;
  }
 }
 local computedRSquared:Nat=={
  if STATICDATA? or not MONT? then 0;
  else if bits=(32@SingleInteger pretend Nat) then {rootRem32:=half rem p;ordinary(rootRem32,rootRem32);}
  else {
   (rootQ64,rootR64):=Chain64__DivStep(0@Nat pretend Bits,1@Nat pretend Bits,p pretend Bits);
   ordinary(rootR64 pretend Nat,rootR64 pretend Nat);
  }
 }
 rSquared ==> (if STATICDATA? then RSQUARED else computedRSquared);
 modulus:Nat==p;
 encode(v:Nat):%=={
  if v>=p then v:=v rem p;
  per(if MONT? then montgomery(v,rSquared) else v);
 }
 decode(v:%):Nat==if MONT? then montgomery(rep v,1) else rep v;
 0:%==per(0@Nat);1:%==encode(1@Nat);
 (x:%)+(y:%):%=={
  a:=rep x;b:=rep y;s:=a+b;
  if bits=(32@SingleInteger pretend Nat) then {if s>=p then s:=s-p;}
  else if s<a or s>=p then s:=s-p;
  per s;
 }
 (x:%)-(y:%):%=={
  a:=rep x;b:=rep y;per(if a>=b then a-b else p-(b-a));
 }
 (x:%)*(y:%):%==per(if MONT? then montgomery(rep x,rep y) else if BARRETT? then barrett(rep x,rep y) else ordinary(rep x,rep y));
 power(x:%,e:Nat):%=={
  r:%:=1;two:Nat:=one+one;
  while e~=0 repeat {if e rem two~=0 then r:=r*x;e:=e quo two;if e~=0 then x:=x*x;}r;
 }
 inverse(x:%):%=={
  if rep x=0 then error "ModularArithmetic: inverse of zero";
  power(x,p-(one+one));
 }
}


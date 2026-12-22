---- recursive-radix.as: library Algorithms "arithmetic-algorithms.ao".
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
#library Algorithms "arithmetic-algorithms.ao"
#library RadixParams "radix-parameters.ao"
#library Radices "radix-conversion.ao"
#library RadixDA "digit-arithmetic.ao"
import from Algorithms,RadixParams,Radices,RadixDA;
+++ Divide-and-conquer grouped radix conversion with caller-owned powers/workspace.
+++ Cutoffs are base GROUP counts at full native-word information density.
+++ Double a leaf limit for each fourfold reduction in ceil(log2(radix)).
+++ On native64, base32 means32 dense groups,128 radix3/10 groups,64 radix36
+++ groups. This measured density rule avoids a table of per-radix cutoffs.
+++ Subproblems at most the effective limit use ClassicalRadixConversion.
+++ Require both base cutoffs>=2. Power-of-two bases always
+++ take the direct linear path, independent of the cutoffs. Build D,D^2,D^4,...
+++ once per entry by squaring, in caller workspace, and reuse across all nodes.
+++ M and D are configured once; no domain construction occurs inside recursion.
+++ All RadixAlgorithm errors and extent/aliasing contracts apply.
RecursiveRadixCore(M:MultiplyAlgorithm,D:DivideAlgorithm,inputLeafCutoff:Nat,outputLeafCutoff:Nat):with {
 fromNativeCapacity:(bits:Nat,radix:Nat)->Nat;
 fromNativeWorkspaceSize:(xLength:Nat,bits:Nat,radix:Nat)->Nat;
 toNativeCapacity:(groups:Nat,radix:Nat)->Nat;
 toNativeWorkspaceSize:(groups:Nat,radix:Nat)->Nat;
 from!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,radix:Nat,
        workspace:NewArray(Digit),workspaceStart:Index,workspaceLength:Nat)->Nat;
 into!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,radix:Nat,
        workspace:NewArray(Digit),workspaceStart:Index,workspaceLength:Nat)->Nat;
}==add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,RadixParameters,DigitArithmetic;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 Layout==>StorageSpanRep(Digit);import from Layout;
 two==>(2@SingleInteger pretend Nat);
 four==>(4@SingleInteger pretend Nat);
 local wordMax:Nat:=max;
 local mSize:(Nat,Nat)->Nat:=workspaceSize$M;
 local mRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->():=setMul!$M;
 local dSize:(Nat,Nat)->Nat:=workspaceSize$D;
 local dRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->():=divide!$D;
 local at(s:Index,n:Nat):Index==s+(n pretend Int);
 local get(a:NewArray(Digit),s:Index,i:Nat):Digit==elt(a,at(s,i));
 local put!(a:NewArray(Digit),s:Index,i:Nat,d:Digit):()=={set!(a,at(s,i),d);}
 ro(a,s,n) ==> (span(a,s,at(s,n))@DigitSpan);
 rw(a,s,n) ==> (span(a,s,at(s,n))@DigitSpanRW);
 local clear!(a:NewArray(Digit),s:Index,n:Nat):()=={i:Nat:=0;while i<n repeat {put!(a,s,i,0);i:=i+1;}}
 local checkCutoffs():()=={if inputLeafCutoff<two or outputLeafCutoff<two then error "Radix: recursive cutoff must be at least two";}
 local leafLimit(base:Nat,upper:Nat):Nat=={
  result:=base;density:=upper;
  while density<=wordBits quo four repeat {
   if result>wordMax quo two then return wordMax;
   result:=result*two;density:=density*four;
  }
  result;
 }
 local split(t:Nat):Nat=={
  h:Nat:=1;half:=t quo two;while h<=half quo two repeat h:=h*two;h;
 }
 local pBound(t:Nat,upper:Nat):Nat==nativeBound(t,upper);
 -- A loose log bound for a small radix can otherwise make the PHYSICAL
 -- divisor nearly as long as the dividend. Keep a substantial quotient:
 -- P(low)<=floor(2*nx/3). Query and execution use this same decomposition.
 -- This balances division geometry without choosing an algorithm inside D.
 local outputSplit(nx:Nat,t:Nat,upper:Nat):Nat=={
  h:=split t;divisorBound:=nx-ceiling(nx,3@SingleInteger pretend Nat);
  while h>1 and pBound(h,upper)>divisorBound repeat h:=h quo two;
  h;
 }
 local cBound(t:Nat,b:Nat):Nat==nativeCapacity(t,b);
 -- D^h uses at most P(h) words. Its squaring destination needs 2*P(h/2)
 -- words, which can exceed P(h) by one; retain that padding in the table.
 local powerCapacity(h:Nat,upper:Nat):Nat==if h=1 then 1 else checkedMul(two,pBound(h quo two,upper));
 local tableSize(h:Nat,upper:Nat):Nat=={
  n:Nat:=0;j:Nat:=1;
  while j<=h repeat {n:=checkedAdd(n,powerCapacity(j,upper));if j=h then break;j:=checkedMul(j,two);}n;
 }
 local powerOffset(h:Nat,upper:Nat):Nat==if h=1 then 0 else tableSize(h quo two,upper);
 local powerScratch(h:Nat,upper:Nat):Nat=={
  n:Nat:=0;j:Nat:=two;
  while j<=h repeat {s:=pBound(j quo two,upper);n:=max(n,mSize(s,s));if j=h then break;j:=checkedMul(j,two);}n;
 }
 local buildPowers!(a:NewArray(Digit),s:Index,h:Nat,digitRadix:Nat,upper:Nat,work:Index,nwork:Nat):()=={
  put!(a,s,0,coerce(digitRadix)$Digit);j:Nat:=two;
  while j<=h repeat {
   prev:=at(s,powerOffset(j quo two,upper));dst:=at(s,powerOffset(j,upper));
   n:=pBound(j quo two,upper);cap:=powerCapacity(j,upper);
   mRun(a,dst,cap,a,prev,n,a,prev,n,a,work,nwork);
   if j=h then break;j:=checkedMul(j,two);
  }
 }
 local intoWork(t:Nat,b:Nat,upper:Nat,leaf:Nat):Nat=={
  if t<=leaf then return 0;
  low:=split t;high:=t-low;
  a:=intoWork(low,b,upper,leaf);z:=if high=low then a else intoWork(high,b,upper,leaf);
  live:=checkedAdd(cBound(low,b),cBound(high,b));
  checkedAdd(live,max(max(a,z),mSize(pBound(high,upper),pBound(low,upper))));
 }
 local quotientCapacity(nx:Nat,high:Nat,low:Nat,ell:Nat,upper:Nat):Nat=={
  -- used(D^low)>=floor(low*ell/W)+1. This bound covers DivideAlgorithm's
  -- quotient extent, including padded source spans. Result q<D^high.
  lower:=checkedAdd((low quo wordBits)*ell+((low rem wordBits)*ell) quo wordBits,1);
  max(pBound(high,upper),if nx>=lower then checkedAdd(nx-lower,1) else 0@Nat);
 }
 local fromWork(nx:Nat,t:Nat,ell:Nat,upper:Nat,leaf:Nat):Nat=={
  if t<=leaf or nx<=1 then return 0;
  low:=outputSplit(nx,t,upper);high:=t-low;nl:=pBound(low,upper);nh:=pBound(high,upper);
  a:=fromWork(nl,low,ell,upper,leaf);z:=if high=low then a else fromWork(nh,high,ell,upper,leaf);
  live:=checkedAdd(quotientCapacity(nx,high,low,ell,upper),nl);
  checkedAdd(live,max(max(a,z),dSize(nx,nl)));
 }
 fromNativeCapacity(h:Nat,b:Nat):Nat==groupCapacity(h,b);
 toNativeCapacity(t:Nat,b:Nat):Nat==nativeCapacity(t,b);
 toNativeWorkspaceSize(t:Nat,b:Nat):Nat=={
  (digitRadix,full?,bits,ell,upper):=radixInfo(b);c:=nativeCapacity(t,b);checkCutoffs();
  leaf:=leafLimit(inputLeafCutoff,upper);
  if bits>0 or t<=leaf then return 0;
  h:=split t;storageSize(checkedAdd(tableSize(h,upper),max(powerScratch(h,upper),intoWork(t,b,upper,leaf))));
 }
 fromNativeWorkspaceSize(nx:Nat,h:Nat,b:Nat):Nat=={
  (digitRadix,full?,bits,ell,upper):=radixInfo b;t:=groupCapacity(h,b);checkCutoffs();
  if ceiling(h,wordBits)>nx then error "Radix: invalid bit bound";
  leaf:=leafLimit(outputLeafCutoff,upper);
  if bits>0 or t<=leaf or nx<=1 then return 0;
  m:=split t;storageSize(checkedAdd(tableSize(m,upper),max(powerScratch(m,upper),fromWork(nx,t,ell,upper,leaf))));
 }
 local intoNode!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,t:Nat,
                  b:Nat,upper:Nat,w:NewArray(Digit),powers:Index,ws:Index,nw:Nat,leaf:Nat):Nat=={
  if t<=leaf then return into!(r,rs,nr,x,xs,t,b)$ClassicalRadixCore;
  low:=split t;high:=t-low;cl:=cBound(low,b);ch:=cBound(high,b);
  ls:=ws;hs:=at(ws,cl);scratch:=at(hs,ch);ns:=nw-cl-ch;
  nl:=intoNode!(w,ls,cl,x,xs,low,b,upper,w,powers,scratch,ns,leaf);
  nh:=intoNode!(w,hs,ch,x,at(xs,low),high,b,upper,w,powers,scratch,ns,leaf);
  if nh=0 then {
   i:Nat:=0;while i<nl repeat {put!(r,rs,i,get(w,ls,i));i:=i+1;}
   while i<nr repeat {put!(r,rs,i,0);i:=i+1;}return nl;
  }
  power:=at(powers,powerOffset(low,upper));
  mRun(r,rs,nr,w,hs,pBound(high,upper),w,power,pBound(low,upper),w,scratch,ns);
  carry:=add!(rw(r,rs,nr),ro(w,ls,nl),0@Digit);
  if carry~=0@Digit then error "Radix: recombination carry invariant";
  significantDigits(ro(r,rs,nr));
 }
 local fromNode!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
                  t:Nat,b:Nat,ell:Nat,upper:Nat,w:NewArray(Digit),powers:Index,ws:Index,nw:Nat,leaf:Nat):Nat=={
  if t<=leaf or nx<=1 then return fromBounded!(r,rs,nr,x,xs,nx,b,t)$ClassicalRadixCore;
  low:=outputSplit(nx,t,upper);high:=t-low;nl:=pBound(low,upper);nh:=pBound(high,upper);
  nq:=quotientCapacity(nx,high,low,ell,upper);qs:=ws;remStart:=at(qs,nq);scratch:=at(remStart,nl);ns:=nw-nq-nl;
  power:=at(powers,powerOffset(low,upper));
  dRun(w,qs,nq,w,remStart,nl,x,xs,nx,w,power,nl,w,scratch,ns);
  usedLow:=fromNode!(r,rs,low,w,remStart,nl,low,b,ell,upper,w,powers,scratch,ns,leaf);
  usedHigh:=fromNode!(r,at(rs,low),nr-low,w,qs,nh,high,b,ell,upper,w,powers,scratch,ns,leaf);
  if usedHigh=0 then usedLow else checkedAdd(low,usedHigh);
 }
 into!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,t:Nat,b:Nat,w:NewArray(Digit),ws:Index,nw:Nat):Nat=={
  (digitRadix,full?,bits,ell,upper):=radixInfo(b);
  required:=toNativeWorkspaceSize(t,b);cap:=nativeCapacity(t,b);
  if nr<cap then error "Radix: insufficient result";
  if nw<required then error "Radix: insufficient workspace";
  i:Nat:=0;while i<t repeat {
   if not full? and coerce(get(x,xs,i))$Digit>=digitRadix then error "Invalid radix digit";
   i:=i+1;
  }
  leaf:=leafLimit(inputLeafCutoff,upper);
  if bits>0 or t<=leaf then return into!(r,rs,nr,x,xs,t,b)$ClassicalRadixCore;
  h:=split t;table:=tableSize(h,upper);scratch:=at(ws,table);ns:=nw-table;
  buildPowers!(w,ws,h,digitRadix,upper,scratch,ns);
  intoNode!(r,rs,nr,x,xs,t,b,upper,w,ws,scratch,ns,leaf);
 }
 from!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,b:Nat,w:NewArray(Digit),ws:Index,nw:Nat):Nat=={
  (digitRadix,full?,bits,ell,upper):=radixInfo b;
  h:=bitLength(ro(x,xs,nx))$DigitArithmetic;t:=groupCapacity(h,b);required:=fromNativeWorkspaceSize(nx,h,b);
  if nr<t then error "Radix: insufficient result";
  if nw<required then error "Radix: insufficient workspace";
  leaf:=leafLimit(outputLeafCutoff,upper);
  if bits>0 or t<=leaf or nx<=1 then return from!(r,rs,nr,x,xs,nx,b)$ClassicalRadixCore;
  m:=split t;table:=tableSize(m,upper);scratch:=at(ws,table);ns:=nw-table;
  buildPowers!(w,ws,m,digitRadix,upper,scratch,ns);
  fromNode!(r,rs,nr,x,xs,nx,t,b,ell,upper,w,ws,scratch,ns,leaf);
 }
}

+++ Small span facade; substantial planning/recursion remains in the scalar core.
+++ The documented RadixAlgorithm contracts and errors apply to every export.
RecursiveRadixConversion(M:MultiplyAlgorithm,D:DivideAlgorithm,inputLeafCutoff:Nat,outputLeafCutoff:Nat):RadixAlgorithm==add {
 import from Nat,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 inline from DigitSpan,DigitSpanRW;
 Layout==>StorageSpanRep(Digit);import from Layout;
 Core==RecursiveRadixCore(M,D,inputLeafCutoff,outputLeafCutoff);
 local fromSize:(Nat,Nat,Nat)->Nat:=fromNativeWorkspaceSize$Core;
 local intoSize:(Nat,Nat)->Nat:=toNativeWorkspaceSize$Core;
 local fromRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Nat,NewArray(Digit),Index,Nat)->Nat:=from!$Core;
 local intoRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Nat,NewArray(Digit),Index,Nat)->Nat:=into!$Core;
 fromNativeCapacity(h:Nat,b:Nat):Nat==groupCapacity(h,b)$RadixParameters;
 toNativeCapacity(t:Nat,b:Nat):Nat==nativeCapacity(t,b)$RadixParameters;
 fromNativeWorkspaceSize(nx:Nat,h:Nat,b:Nat):Nat==fromSize(nx,h,b);
 toNativeWorkspaceSize(t:Nat,b:Nat):Nat==intoSize(t,b);
 fromNative!(r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat=={
  rr:=r pretend Layout;xx:=x pretend Layout;ww:=w pretend Layout;
  fromRun(rr.data,rr.first,length r,xx.data,xx.first,length x,b,ww.data,ww.first,length w);
 }
 toNative!(r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat=={
  rr:=r pretend Layout;xx:=x pretend Layout;ww:=w pretend Layout;
  intoRun(rr.data,rr.first,length r,xx.data,xx.first,length x,b,ww.data,ww.first,length w);
 }
}

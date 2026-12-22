---- recip-core.as: Lower-bound integer Newton iteration from 89ea1b04
---- bn_div.h and its reviewed.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Lower-bound integer Newton iteration from 89ea1b04 bn_div.h and its reviewed
-- Aldor draft, completed with exact residuals and a blocked quotient algorithm.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library Algorithms "arithmetic-algorithms.ao"
#library DA "digit-arithmetic.ao"
#library CDCore "division-core.ao"
import from Algorithms,DA,CDCore;

ReciprocalCore(M:MultiplyAlgorithm):with {
 workspaceSize:(xLength:Nat,yLength:Nat)->Nat;
 remainderWorkspaceSize:(xLength:Nat,yLength:Nat)->Nat;
 run!:(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
       x:NewArray(Digit),xs:Index,lx:Nat,y:NewArray(Digit),ys:Index,ly:Nat,
       workspace:NewArray(Digit),ws:Index,nw:Nat,wantQ:Boolean)->();
}==add {
 import from Nat,Int,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,M;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 Bits ==> Bits64$MachineNew;
 import {
  Chain64__DivStep:(Bits,Bits,Bits)->(Bits,Bits);
  NatW__AddChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew);
 } from Builtin;
 local plus(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__AddChk(a pretend NatW$MachineNew,b pretend NatW$MachineNew);
  if not(ok pretend Boolean) then error "ReciprocalDivision: workspace overflow";
  v pretend Nat;
 }
 local at(i:Index,n:Nat):Index==i+(n pretend Int);
 local ro(a:NewArray(Digit),s:Index,n:Nat):DigitSpan==span(a,s,at(s,n));
 local rw(a:NewArray(Digit),s:Index,n:Nat):DigitSpanRW==span(a,s,at(s,n));
 local get(a:NewArray(Digit),s:Index,n:Nat):Nat==coerce(elt(a,at(s,n)))$Digit;
 local put!(a:NewArray(Digit),s:Index,n:Nat,d:Nat):()=={set!(a,at(s,n),coerce(d)$Digit);}
 local clear!(a:NewArray(Digit),s:Index,n:Nat):()=={
  i:Nat:=0;while i<n repeat {put!(a,s,i,0);i:=i+1;}
 }
 local localSize(n:Nat):Nat=={
  n2:=plus(n,n);n4:=plus(n2,n2);n8:=plus(n4,n4);
  plus(plus(n8,n),8@SingleInteger pretend Nat);
 }
 -- Backwards halving gives ceil(n/2^j) stages, each at most twice its
 -- predecessor, avoiding an almost duplicate final stage just above 2^j.
 local nextPrecision(k:Nat,n:Nat):Nat=={
  t:=n;two:Nat:=2@SingleInteger pretend Nat;
  half:=(t quo two)+(t rem two);
  while half>k repeat {t:=half;half:=(t quo two)+(t rem two);}t;
 }
 local multSize(n:Nat):Nat=={
  n1:=plus(n,1);n2:=plus(n,n);z:=plus(n1,1);
  bound:=max(workspaceSize(n2,z)$M,workspaceSize(n1,n)$M);
  k:Nat:=1;previous:Nat:=1;
  while true repeat {
   k1:=plus(k,1);k2:=plus(k1,1);d:=plus(plus(k,k),1);
   bound:=max(bound,max(workspaceSize(k2,k1)$M,workspaceSize(k2,d)$M));
   if k>1 then {
    oldCount:=plus(previous,2@SingleInteger pretend Nat);
    bound:=max(bound,max(workspaceSize(oldCount,k1)$M,workspaceSize(oldCount,plus(plus(k,previous),1))$M));
   }
   if k=n then break;previous:=k;k:=nextPrecision(k,n);
  }
  bound;
 }
 workspaceSize(nx:Nat,ny:Nat):Nat=={
  if nx=0 or ny<=1 then return 0;
  plus(localSize(ny),multSize(ny));
 }
 remainderWorkspaceSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny);

 -- Leading zeros need not enlarge supplied multiplication problems. Query
 -- the actual trimmed shape; a generic M need not have monotone workspace
 -- requirements. If it would exceed our planned storage, use the original
 -- already-planned shape. Both products are exact and overwrite the same r.
 local multiply!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
                 y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  ax:=significantDigits ro(x,xs,nx);by:=significantDigits ro(y,ys,ny);
  if workspaceSize(ax,by)$M<=nw then {
   setMul!(r,rs,nr,x,xs,ax,y,ys,by,w,ws,nw)$M;
  }
  else {
   setMul!(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw)$M;
  }
 }
 -- D_k=ceil(Y/B^(n-k)), Y=y*B^(n-significant). The lowest nonzero
 -- input digit determines whether the omitted prefix tail needs rounding up.
 local prefix!(w:NewArray(Digit),us:Index,k:Nat,y:NewArray(Digit),ys:Index,
               significant:Nat,lowest:Nat):()=={
  clear!(w,us,k+1);i:Nat:=0;
  if k>=significant then {
   padding:=k-significant;
   while i<significant repeat {put!(w,us,padding+i,get(y,ys,i));i:=i+1;}
  }
  else {
   first:=significant-k;
   while i<k repeat {put!(w,us,i,get(y,ys,first+i));i:=i+1;}
   if lowest<first then ignore:=add!(rw(w,us,k+1),1@Digit);
  }
 }
 -- Exact prefix reciprocals at backwards-halved stages ending at n. No truncated low product is
 -- approximated: whole-digit downward division is exact. Each scaled previous
 -- reciprocal is a lower bound at least one third of the next true reciprocal.
 local inverse!(y:NewArray(Digit),ys:Index,significant:Nat,n:Nat,
                w:NewArray(Digit),zs:Index,ds:Index,ps:Index,us:Index,ts:Index,
                ms:Index,mn:Nat):()=={
  -- INVERSE-TRACE
  lowest:Nat:=0;while get(y,ys,lowest)=0 repeat lowest:=lowest+1;
  clear!(w,zs,n+1+1);prefix!(w,us,1,y,ys,significant,lowest);
  denominator:=get(w,us,0);
  if get(w,us,1)~=0 then put!(w,zs,1,1);
  else if denominator=1 then put!(w,zs,1+1,1);
  else {
   (qh,rh):=Chain64__DivStep(0@Nat pretend Bits,1@Nat pretend Bits,denominator pretend Bits);
   (ql,rl):=Chain64__DivStep(0@Nat pretend Bits,rh,denominator pretend Bits);
   put!(w,zs,0,ql pretend Nat);put!(w,zs,1,qh pretend Nat);
  }
  k:Nat:=1;
  while k<n repeat {
   previousK:=k;nextK:=nextPrecision(k,n);extra:=nextK-k;i:=k+1+1;
   while i>0 repeat {i:=i-1;put!(w,zs,i+extra,get(w,zs,i));}
   clear!(w,zs,extra);k:=nextK;
   prefix!(w,us,k,y,ys,significant,lowest);
   kc:=k+1+1;dc:=k+k+1;pc:=k+k+k+1+1+1;
   zv:=rw(w,zs,kc);dv:=rw(w,ds,dc);denom:=ro(w,us,k+1);
   -- Three times D fits k+1 digits, even when D=B^k.
   ignore:=setMul!(rw(w,ts,k+1),denom,3@SingleInteger pretend Digit,0@Digit);
   threshold:=ro(w,ts,k+1);
   firstIteration?:Boolean:=true;
   while true repeat {
    -- Initially z=B^extra*zPrevious, so these low digits are exactly zero.
    -- The shifted product is exact, not an approximate clipped product.
    if firstIteration? then {
     clear!(w,ps,extra);
     multiply!(w,at(ps,extra),pc-extra,w,at(zs,extra),previousK+1+1,w,us,k+1,w,ms,mn);
    }
    else multiply!(w,ps,pc,w,zs,kc,w,us,k+1,w,ms,mn);
    clear!(w,ds,dc);put!(w,ds,k+k,1);
    borrow:=setSub!(dv,coerce(dv),ro(w,ps,dc),0@Digit);
    if borrow~=0@Digit then error "ReciprocalDivision: reciprocal lower-bound invariant";
    if compare(coerce(dv),threshold)<0@Int then break;
    -- d=A-D*z also has the same exact low zero digits on the first step.
    if firstIteration? then {
     clear!(w,ps,extra+extra);
     multiply!(w,at(ps,extra+extra),pc-extra-extra,w,at(zs,extra),previousK+1+1,w,at(ds,extra),dc-extra,w,ms,mn);
    }
    else multiply!(w,ps,pc,w,zs,kc,w,ds,dc,w,ms,mn);
    correction:=ro(w,at(ps,k+k),kc);
    if significantDigits(correction)=0 then error "ReciprocalDivision: Newton progress invariant";
    carry:=add!(zv,correction,0@Digit);
    if carry~=0@Digit then error "ReciprocalDivision: reciprocal overflow";
    firstIteration?:=false;
   }
   fixes:Nat:=0;
   while compare(coerce(dv),denom)>=0@Int repeat {
    if fixes=1+1 then error "ReciprocalDivision: reciprocal correction bound";
    ignore:=sub!(dv,denom,0@Digit);ignore:=add!(zv,1@Digit);fixes:=fixes+1;
   }
  }
 }
 local invert:(NewArray(Digit),Index,Nat,Nat,NewArray(Digit),Index,Index,Index,Index,Index,Index,Nat)->() := inverse!;

 run!(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
            x:NewArray(Digit),xs:Index,lx:Nat,y:NewArray(Digit),ys:Index,ly:Nat,
            w:NewArray(Digit),ws:Index,nw:Nat,wantQ:Boolean):()=={
  nx:=significantDigits ro(x,xs,lx);significant:=significantDigits ro(y,ys,ly);
  if significant=0 then error "ReciprocalDivision: division by zero";
  if nr<min(nx,significant) then error "ReciprocalDivision: insufficient remainder";
  if wantQ and nx>=significant and (nx>significant or compare(ro(x,xs,nx),ro(y,ys,significant))>=0@Int) and nq<nx-significant+1 then error "ReciprocalDivision: insufficient quotient";
  required:=workspaceSize(lx,ly);
  if nw<required then error "ReciprocalDivision: insufficient workspace";
  if significant<=1 or nx<=significant+1 then {
   run!(q,qs,nq,r,rs,nr,x,xs,lx,y,ys,ly,w,ws,nw,wantQ)$ClassicalDivisionCore;return;
  }
  if nr<significant then error "ReciprocalDivision: insufficient remainder";
  if wantQ and nq<nx-significant+1 then error "ReciprocalDivision: insufficient quotient";
  n:=ly;h:=plus(n,significant);
  needed:=required;
  if nw<needed then error "ReciprocalDivision: insufficient workspace";
  n2:=n+n;zc:=n+1+1;dc:=n2+1;pc:=n2+n+1+1+1;uc:=n2+1;qc:=n+1;
  zs:=ws;ds:=at(zs,zc);ps:=at(ds,dc);us:=at(ps,pc);ts:=at(us,uc);ms:=at(ts,qc);
  mn:=nw-localSize(n);yv:=ro(y,ys,n);
  uv:=rw(w,us,uc);tv:=rw(w,ts,qc);
  invert(y,ys,significant,n,w,zs,ds,ps,us,ts,ms,mn);
  clear!(r,rs,nr);if wantQ then clear!(q,qs,nq);
  block:=((nx-1) quo n)*n;firstBlock?:Boolean:=true;
  while true repeat {
   clear!(w,us,uc);i:Nat:=0;
   while i<significant repeat {put!(w,us,n+i,get(r,rs,i));i:=i+1;}
   i:=0;while i<min(n,nx-block) repeat {put!(w,us,i,get(x,xs,block+i));i:=i+1;}
   -- The leading block has at most n digits. For ordinary unpadded
   -- divisors its quotient has at most one digit: use the linear classical
   -- leaf instead of two full products. No owning quotient is constructed.
   if firstBlock? and min(n,nx-block)<=significant+1 then {
    run!(w,ts,qc,r,rs,nr,w,us,min(n,nx-block),y,ys,ly,w,ps,pc,true)$ClassicalDivisionCore;
   }
   else {
   multiply!(w,ps,pc,w,us,n2,w,zs,zc,w,ms,mn);
   i:=0;while i<qc repeat {put!(w,ts,i,get(w,ps,h+i));i:=i+1;}
   multiply!(w,ps,pc,w,ts,qc,y,ys,n,w,ms,mn);
   borrow:=setSub!(uv,coerce(uv),ro(w,ps,uc),0@Digit);
   if borrow~=0@Digit then error "ReciprocalDivision: quotient lower-bound invariant";
   if compare(coerce(uv),yv)>=0@Int then {
    ignore:=sub!(uv,yv,0@Digit);ignore:=add!(tv,1@Digit);
   }
   if compare(coerce(uv),yv)>=0@Int then error "ReciprocalDivision: quotient correction bound";
   i:=0;while i<significant repeat {put!(r,rs,i,get(w,us,i));i:=i+1;}
   }
   firstBlock?:=false;
   if wantQ then {
    i:=0;while i<n and block+i<nq repeat {put!(q,qs,block+i,get(w,ts,i));i:=i+1;}
   }
   if block=0 then break;block:=block-n;
  }
 }
}

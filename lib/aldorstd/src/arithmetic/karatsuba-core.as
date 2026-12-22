---- karatsuba-core.as: Out-of-line serial implementation; descriptors never
---- cross recursion boundaries.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Out-of-line serial implementation; descriptors never cross recursion boundaries.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library DALib "digit-arithmetic.ao"
#library CMLib "classical-multiplication.ao"
import from DALib,CMLib;
KaratsubaCore: with {
 workspaceSize:(Nat,Nat,Nat)->Nat;
 setProduct!:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Nat)->();
 recur!:(NewArray(Digit),Index,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->();
} == add {
 import from Nat,Int,Index,Digit,Boolean,NewArray(Digit),DigitSpan,DigitSpanRW;
 import from DigitArithmetic,ClassicalMultiplication;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 inline from DigitArithmetic,ClassicalMultiplication;
 import { NatW__AddChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew); } from Builtin;
 local plus(a:Nat,b:Nat):Nat == {
  (v,ok):=NatW__AddChk(a pretend NatW$MachineNew,b pretend NatW$MachineNew);
  if not(ok pretend Boolean) then error "Karatsuba: workspace overflow";
  v pretend Nat;
 }
 local at(i:Index,n:Nat):Index == i+(n pretend Int);
 local ro(a:NewArray(Digit),i:Index,n:Nat):DigitSpan == span(a,i,at(i,n));
 local rw(a:NewArray(Digit),i:Index,n:Nat):DigitSpanRW == span(a,i,at(i,n));
 local clear!(a:NewArray(Digit),i:Index,n:Nat):() == {
  last:=at(i,n);while i<last repeat {set!(a,i,0@Digit);i:=next i;}
 }
 local balancedBound(n:Nat,c:Nat):Nat=={
  total:Nat:=0;
  while n>c repeat {
   m:=n quo (1@Nat+1)+n rem (1@Nat+1);
   twice:=plus(m,m);total:=plus(total,plus(plus(twice,twice),1));n:=m;
  }
  total;
 }
 workspaceSize(nx:Nat,ny:Nat,c:Nat):Nat=={
  if c=0 then error "Karatsuba: cutoff must be positive";
  if min(nx,ny)<=c then return 0;
  n:=max(nx,ny);shorter:=min(nx,ny);m:=n quo (1@Nat+1)+n rem (1@Nat+1);
  -- Archived asymmetric local product, followed by a uniform child bound.
  -- Both children have maximum extent<=m; no monotonicity assumption about
  -- asymmetric exact requirements, and no branching workspace-plan recursion.
  if shorter<=m then return plus(plus(shorter,n-m),balancedBound(m,c));
  balancedBound(n,c);
 }
 -- Arrays and scalar offsets cross recursion boundaries; descriptors do not.
 -- The public wrapper unpacks the shared private layout, without exposing data
 -- through the read-only Span interface. Leaves/combinations use existing spans.
 recur!(r:NewArray(Digit),rs:Index,x:NewArray(Digit),xs:Index,nx:Nat,
              y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,c:Nat):() == {
  if nx>ny then {recur!(r,rs,y,ys,ny,x,xs,nx,w,ws,c);return;}
  nr:=nx+ny;
  if nx<=c then {setMul!(rw(r,rs,nr),ro(x,xs,nx),ro(y,ys,ny),rw(w,ws,0))$ClassicalMultiplication;return;}
  m:=ny quo (1@Nat+1)+ny rem (1@Nat+1);
  if nx<=m then {
   zc:=nx+ny-m; rest:=at(ws,zc);
   recur!(r,rs,x,xs,nx,y,ys,m,w,rest,c);
   recur!(w,ws,x,xs,nx,y,at(ys,m),ny-m,w,rest,c);
   clear!(r,at(rs,nx+m),ny-m);
   carry:=add!(rw(r,at(rs,m),nr-m),ro(w,ws,zc),0@Digit);
   if carry~=0@Digit then error "Karatsuba: asymmetric carry";
  }
  else {
   twoM:=m+m; middle:=twoM+1;
   dx:=at(ws,middle);dy:=at(dx,m);rest:=at(dy,m);
   recur!(r,rs,x,xs,m,y,ys,m,w,rest,c);
   recur!(r,at(rs,twoM),x,at(xs,m),nx-m,y,at(ys,m),ny-m,w,rest,c);
   xlow:=ro(x,xs,m);xhigh:=ro(x,at(xs,m),nx-m);
   ylow:=ro(y,ys,m);yhigh:=ro(y,at(ys,m),ny-m);
   xge:=compare(xhigh,xlow)>=0@Int;yge:=compare(yhigh,ylow)>=0@Int;
   if xge then ignore:=setSub!(rw(w,dx,m),xhigh,xlow,0@Digit)
   else ignore:=setSub!(rw(w,dx,m),xlow,xhigh,0@Digit);
   if yge then ignore:=setSub!(rw(w,dy,m),yhigh,ylow,0@Digit)
   else ignore:=setSub!(rw(w,dy,m),ylow,yhigh,0@Digit);
   recur!(w,ws,w,dx,m,w,dy,m,w,rest,c);
   set!(w,at(ws,twoM),0@Digit);
   mid:=rw(w,ws,middle);z0:=ro(r,rs,twoM);z2:=ro(r,at(rs,twoM),nr-twoM);
   if xge=yge then {
    high:=setAddSub!(mid,z0,z2,coerce mid);
    if high~=0@Int then error "Karatsuba: middle borrow/carry mismatch";
   }
   else {
    carry:=setAdd!(mid,z0,z2,coerce mid);
    if carry~=0@Digit then error "Karatsuba: middle overflow";
   }
   -- The full nonnegative middle fits the shifted result extent; any omitted
   -- high workspace digit is zero. No normalization scan or negative Natural.
   carry:=add!(rw(r,at(rs,m),nr-m),ro(w,ws,min(middle,nr-m)),0@Digit);
   if carry~=0@Digit then error "Karatsuba: recombination overflow";
  }
 }
 setProduct!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat,c:Nat):()=={
  need:=plus(nx,ny);
  if nr<need or nw<workspaceSize(nx,ny,c) then error "Karatsuba: insufficient extent";
  recur!(r,rs,x,xs,nx,y,ys,ny,w,ws,c);
  clear!(r,at(rs,need),nr-need);
 }

}

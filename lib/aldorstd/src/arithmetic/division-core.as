---- division-core.as: Normalized classical division, adapted from bn_div.h at
---- 89ea1b04.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Normalized classical division, adapted from bn_div.h at 89ea1b04.
-- Private scalarized boundary: no span descriptor escapes into the digit loop.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library DA "digit-arithmetic.ao"
import from DA;
ClassicalDivisionCore:with {
 workspaceSize:(xLength:Nat,yLength:Nat)->Nat;
 remainderPrepared!:(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,lx:Nat,y:NewArray(Digit),ys:Index,ly:Nat,w:NewArray(Digit),ws:Index,nw:Nat)->();
 run!:(q:NewArray(Digit),qs:Index,nq:Nat,
       r:NewArray(Digit),rs:Index,nr:Nat,
       x:NewArray(Digit),xs:Index,lx:Nat,
       y:NewArray(Digit),ys:Index,ly:Nat,
       w:NewArray(Digit),ws:Index,nw:Nat,quotient?:Boolean)->();
}==add {
 import from Nat,Int,Index,Digit,Boolean,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,SingleInteger;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 Bits ==> Bits64$MachineNew;
 import {
  Chain64__DivStep:(Bits,Bits,Bits)->(Bits,Bits);
  Chain64__MulLoHI:(Bits,Bits)->(Bits,Bits);
  NatW__AddChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew);
 } from Builtin;
 local at(i:Index,n:Nat):Index==i+(n pretend Int);
 local ro(a:NewArray(Digit),s:Index,n:Nat):DigitSpan==span(a,s,at(s,n));
 local rw(a:NewArray(Digit),s:Index,n:Nat):DigitSpanRW==span(a,s,at(s,n));
 local get(a:NewArray(Digit),s:Index,n:Nat):Nat==coerce(elt(a,at(s,n)))$Digit;
 local put!(a:NewArray(Digit),s:Index,n:Nat,d:Nat):()=={set!(a,at(s,n),coerce(d)$Digit);}
 local clear!(a:NewArray(Digit),s:Index,n:Nat):()=={
  i:Nat:=0;while i<n repeat {put!(a,s,i,0);i:=i+1;}
 }
 workspaceSize(nx:Nat,ny:Nat):Nat=={
  if nx=0 or ny<=1 then return 0;
  (v,ok):=NatW__AddChk(nx pretend NatW$MachineNew,1@Nat pretend NatW$MachineNew);
  if not(ok pretend Boolean) then error "ClassicalDivision: workspace overflow";
  v pretend Nat;
 }
 remainderPrepared!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,lx:Nat,
                    y:NewArray(Digit),ys:Index,ly:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  run!(r,rs,0,r,rs,nr,x,xs,lx,y,ys,ly,w,ws,nw,false);
 }
 run!(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
      x:NewArray(Digit),xs:Index,lx:Nat,y:NewArray(Digit),ys:Index,ly:Nat,
      w:NewArray(Digit),ws:Index,nw:Nat,wantQ:Boolean):()=={
  nx:=significantDigits ro(x,xs,lx);ny:=significantDigits ro(y,ys,ly);
  if ny=0 then error "ClassicalDivision: division by zero";
  if nr<min(nx,ny) then error "ClassicalDivision: insufficient remainder";
  smaller?:Boolean:=nx<ny;
  if nx=ny then smaller?:=compare(ro(x,xs,nx),ro(y,ys,ny))<0@Int;
  if wantQ then {
   if not smaller? and nq<nx-ny+1 then error "ClassicalDivision: insufficient quotient";
   clear!(q,qs,nq);
  }
  if smaller? then {
   i:Nat:=0;while i<nx repeat {put!(r,rs,i,get(x,xs,i));i:=i+1;}
   while i<nr repeat {put!(r,rs,i,0);i:=i+1;}return;
  }
  if ny=1 then {
   divisor:=get(y,ys,0);remainderWord:Nat:=0;i:=nx;
   while i>0 repeat {
    i:=i-1;(qd,rd):=Chain64__DivStep(get(x,xs,i) pretend Bits,remainderWord pretend Bits,divisor pretend Bits);
    if wantQ then put!(q,qs,i,qd pretend Nat);
    remainderWord:=rd pretend Nat;
   }
   clear!(r,rs,nr);put!(r,rs,0,remainderWord);return;
  }
  if nw<workspaceSize(lx,ly) then error "ClassicalDivision: insufficient workspace";
  -- The divisor lives in r until the final remainder copy, as in the archive.
  k:Nat:=(64@SingleInteger pretend Nat)-bitLength(ro(y,at(ys,ny-1),1));
  ignore:=setShiftUp!(rw(w,ws,nx+1),ro(x,xs,nx),k,0@Digit);
  ignore:=setShiftUp!(rw(r,rs,ny),ro(y,ys,ny),k,0@Digit);
  head:=get(r,rs,ny-1);second:=get(r,rs,ny-(1@Nat+1));
  j:=nx-ny+1;
  while j>0 repeat {
   j:=j-1;high:=get(w,ws,j+ny);low:=get(w,ws,j+ny-1);
   local qhat:Nat;local rhat:Nat;local rOverflow:Boolean;
   -- A normalized step has high<=head. Equality estimates B or B+1:
   -- clamp to B-1 without ever asking DivStep for an overflowing quotient.
   if high=head then {qhat:=max@Nat;rhat:=low+head;rOverflow:=rhat<low;}
   else {
    (qd,rd):=Chain64__DivStep(low pretend Bits,high pretend Bits,head pretend Bits);
    qhat:=qd pretend Nat;rhat:=rd pretend Nat;rOverflow:=false;
   }
   while not rOverflow repeat {
    (pl,ph):=Chain64__MulLoHI(qhat pretend Bits,second pretend Bits);
    tail:=get(w,ws,j+ny-(1@Nat+1));
    if (ph pretend Nat)<rhat or ((ph pretend Nat)=rhat and (pl pretend Nat)<=tail) then break;
    qhat:=qhat-1;old:=rhat;rhat:=rhat+head;rOverflow:=rhat<old;
   }
   row:=rw(w,at(ws,j),ny+1);
   borrow:=subMul!(row,ro(r,rs,ny),coerce(qhat)$Digit,0@Digit);
   if borrow~=0@Digit then {
    qhat:=qhat-1;carry:=add!(row,ro(r,rs,ny),0@Digit);
   }
   if wantQ then put!(q,qs,j,qhat);
  }
  ignore:=setShiftDown!(rw(r,rs,ny),ro(w,ws,ny),k,0@Digit);
  i:=ny;
  while i<nr repeat {put!(r,rs,i,0);i:=i+1;}
 }
}

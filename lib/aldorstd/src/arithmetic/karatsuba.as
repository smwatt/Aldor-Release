---- karatsuba.as: Serial difference-product and asymmetric splitting from
---- multiply.h, 89ea1b04.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Serial difference-product and asymmetric splitting from multiply.h, 89ea1b04.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library KCore "karatsuba-core.ao"
import from KCore;
#library DALib "digit-arithmetic.ao"
#library CMLib "classical-multiplication.ao"
import from DALib,CMLib;
#library Algorithms "arithmetic-algorithms.ao"
import from Algorithms;
+++ Serial archive adaptation; require cutoff>=1. A subproblem whose shorter
+++ extent is <=cutoff uses classical multiplication (including zero operands).
+++ workspaceSize is zero for a classical leaf; otherwise sum 4*ceil(L/2)+1
+++ along halving levels from L=max operand extents until L<=cutoff. Checked sizes.
+++ Each level reserves the middle product/differences and reuses child workspace;
+++ For an asymmetric first split use its local shorter+L-ceil(L/2) product
+++ plus the uniform child bound at ceil(L/2), avoiding the larger balanced
+++ first-level reservation. No branching planner or recursive allocation.
+++ addMulWorkspaceSize additionally reserves xLength+yLength product digits,
+++ then accumulates that product, following the archived three-way policy.
+++ A classical accumulating leaf delegates directly and requires zero workspace.
KaratsubaMultiplication(cutoff:Nat):MultiplyAlgorithm == add {
 import from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,Boolean;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 import from DigitArithmetic;
 inline from DigitArithmetic,ClassicalMultiplication;
 if cutoff=0 then error "Karatsuba: cutoff must be positive";
 workspaceSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny,cutoff)$KaratsubaCore;
 addMulWorkspaceSize(nx:Nat,ny:Nat):Nat=={
  if min(nx,ny)<=cutoff then return 0;
  k:=workspaceSize(nx,ny);if nx>max@Nat-ny or nx+ny>max@Nat-k then error "Karatsuba: workspace overflow";
  nx+ny+k;
 }
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  setProduct!(rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w,cutoff)$KaratsubaCore;
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
         y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  setProduct!(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw,cutoff)$KaratsubaCore;
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit=={
  nx:=length x;ny:=length y;
  if min(nx,ny)<=cutoff then return addMul!(r,x,y,w)$ClassicalMultiplication;
  if nx>length(r) or ny>length(r)-nx then error "Karatsuba: insufficient result";
  if length(w)<addMulWorkspaceSize(nx,ny) then error "Karatsuba: insufficient accumulating workspace";
  n:=nx+ny;temp:=subspan(w,start w,start(w)+(n pretend Int));
  setMul!(temp,x,y,subspan(w,limit temp,limit w));
  add!(r,coerce(temp),0@Digit);
 }
}

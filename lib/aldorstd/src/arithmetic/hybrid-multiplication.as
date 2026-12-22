---- hybrid-multiplication.as: Algorithm composition only: storage belongs to
---- the caller.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Algorithm composition only: storage belongs to the caller.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library HMAlgorithms "arithmetic-algorithms.ao"
#library HMClassical "classical-multiplication.ao"
#library HMKaratsuba "karatsuba.ao"
#library HMNTT "ntt.ao"
import from HMAlgorithms,HMClassical,HMKaratsuba,HMNTT;
+++ Configure a nonallocating multiplication policy for algorithm composition.
+++ Use classical when min(xLength,yLength)<karatsubaAt, Karatsuba below nttAt,
+++ otherwise NTT. Recursive Karatsuba leaves use recursiveCutoff.
+++ Queries and execution use the SAME physical extents, including high zeros.
+++ Require 1<=recursiveCutoff<karatsubaAt<=nttAt. All MultiplyAlgorithm
+++ overwrite/accumulate, aliasing and caller-owned workspace contracts apply.
HybridMultiplication(recursiveCutoff:Nat,karatsubaAt:Nat,nttAt:Nat):MultiplyAlgorithm==add {
 import from Nat,Int,Index,Digit,Boolean,NewArray(Digit),DigitSpan,DigitSpanRW,SingleInteger;
 inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 CM==ClassicalMultiplication;KM==KaratsubaMultiplication(recursiveCutoff);NM==NTTMultiplication;
 if recursiveCutoff=0 or karatsubaAt<=recursiveCutoff or nttAt<karatsubaAt then error "HybridMultiplication: invalid cutoffs";
 Raw ==> (NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->();
 Acc ==> (DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->Digit;
 local cSize:(Nat,Nat)->Nat:=workspaceSize$CM;local cAddSize:(Nat,Nat)->Nat:=addMulWorkspaceSize$CM;
 local kSize:(Nat,Nat)->Nat:=workspaceSize$KM;local kAddSize:(Nat,Nat)->Nat:=addMulWorkspaceSize$KM;
 local nSize:(Nat,Nat)->Nat:=workspaceSize$NM;local nAddSize:(Nat,Nat)->Nat:=addMulWorkspaceSize$NM;
 local cRaw:Raw:=setMul!$CM;local kRaw:Raw:=setMul!$KM;local nRaw:Raw:=setMul!$NM;
 local cAcc:Acc:=addMul!$CM;local kAcc:Acc:=addMul!$KM;local nAcc:Acc:=addMul!$NM;
 workspaceSize(nx:Nat,ny:Nat):Nat=={
  shorter:=min(nx,ny);
  if shorter<karatsubaAt then cSize(nx,ny);
  else if shorter<nttAt then kSize(nx,ny);
  else nSize(nx,ny);
 }
 addMulWorkspaceSize(nx:Nat,ny:Nat):Nat=={
  shorter:=min(nx,ny);
  if shorter<karatsubaAt then cAddSize(nx,ny);
  else if shorter<nttAt then kAddSize(nx,ny);
  else nAddSize(nx,ny);
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
         y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  shorter:=min(nx,ny);
  if shorter<karatsubaAt then cRaw(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
  else if shorter<nttAt then kRaw(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
  else nRaw(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
 }
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  setMul!(rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w);
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit=={
  shorter:=min(length x,length y);
  if shorter<karatsubaAt then cAcc(r,x,y,w);
  else if shorter<nttAt then kAcc(r,x,y,w);
  else nAcc(r,x,y,w);
 }
}

---- hybrid-division.as: library Algorithms "arithmetic-algorithms.ao".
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
#library CDLibrary "classical-division.ao"
#library RDLibrary "reciprocal-division.ao"
import from Algorithms,CDLibrary,RDLibrary;
+++ Configure classical/reciprocal selection for clients such as recursive radix
+++ conversion. Select from physical lengths in BOTH the query and execution.
+++ Use reciprocal iff ny>=divisorCutoff and nx-ny>=max(quotientCutoff,ny/2).
+++ Short/equal operands and single-digit division remain classical. M is passed
+++ unchanged to both algorithms. No storage or descriptors are allocated at Q3.
HybridDivision(M:MultiplyAlgorithm,divisorCutoff:Nat,quotientCutoff:Nat):DivideAlgorithm==add {
 import from Nat,Index,Digit,NewArray(Digit),Boolean,SingleInteger,DigitSpan,DigitSpanRW;
 inline from Nat,Index,DigitSpan,DigitSpanRW;
 Layout==>StorageSpanRep(Digit);import from Layout;
 DC==ClassicalDivision(M);DR==ReciprocalDivision(M);
 local classicalSize:(Nat,Nat)->Nat:=workspaceSize$DC;
 local reciprocalSize:(Nat,Nat)->Nat:=workspaceSize$DR;
 local classicalRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->():=divide!$DC;
 local reciprocalRun:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat)->():=divide!$DR;
 local classicalRem:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->():=remainder!$DC;
 local reciprocalRem:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->():=remainder!$DR;
 local useReciprocal?(nx:Nat,ny:Nat):Boolean==ny>1 and nx>=ny and ny>=divisorCutoff and nx-ny>=max(quotientCutoff,ny quo (2@SingleInteger pretend Nat));
 workspaceSize(nx:Nat,ny:Nat):Nat==if useReciprocal?(nx,ny) then reciprocalSize(nx,ny) else classicalSize(nx,ny);
 remainderWorkspaceSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny);
 divide!(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
         x:NewArray(Digit),xs:Index,nx:Nat,y:NewArray(Digit),ys:Index,ny:Nat,
         w:NewArray(Digit),ws:Index,nw:Nat):()=={
  if useReciprocal?(nx,ny) then reciprocalRun(q,qs,nq,r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
  else classicalRun(q,qs,nq,r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
 }
 divide!(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  qq:=q pretend Layout;rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  divide!(qq.data,qq.first,length q,rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w);
 }
 remainder!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  if useReciprocal?(length x,length y) then reciprocalRem(r,x,y,w);else classicalRem(r,x,y,w);
 }
}

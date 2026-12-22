---- classical-division.as: library Algorithms "arithmetic-algorithms.ao".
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
#library Core "division-core.ao"
import from Algorithms,Core;
+++ Normalized classical division adapted from 89ea1b04 bn_div.h.
+++ M is the required multiplication configuration; classical digit division
+++ uses subMul! rows and needs no general multiplication workspace.
+++ High zero digits are accepted; no caller normalization is required.
+++ Query workspace with physical operand lengths. If xLength=0 or yLength<=1
+++ the bound is zero; otherwise it is xLength+1 (checked). The extra digit
+++ receives normalization carry. The normalized divisor occupies r temporarily.
+++ Both workspace queries have this same bound; remainder! never stores quotient.
+++ Source/result extents, disjointness and initialization follow DivideAlgorithm.
+++ Empty x yields zero quotient/remainder. A zero magnitude divisor is an error.
+++ Overwrite all result padding, without reading previous destination contents.
+++ No allocation at entry, in digit loops or on remainder-only calls at Q3.
ClassicalDivision(M:MultiplyAlgorithm):DivideAlgorithm==add {
 import from Nat,DigitSpan,DigitSpanRW;
 inline from Nat,DigitSpan,DigitSpanRW;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 workspaceSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny)$ClassicalDivisionCore;
 remainderWorkspaceSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny)$ClassicalDivisionCore;
 divide!(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  qq:=q pretend Layout;rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  run!(qq.data,qq.first,length(q),rr.data,rr.first,length(r),xx.data,xx.first,length(x),yy.data,yy.first,length(y),ww.data,ww.first,length(w),true)$ClassicalDivisionCore;
 }
 divide!(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
         x:NewArray(Digit),xs:Index,nx:Nat,y:NewArray(Digit),ys:Index,ny:Nat,
         w:NewArray(Digit),ws:Index,nw:Nat):()==
  run!(q,qs,nq,r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw,true)$ClassicalDivisionCore;
 remainder!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  remainderPrepared!(rr.data,rr.first,length(r),xx.data,xx.first,length(x),yy.data,yy.first,length(y),ww.data,ww.first,length(w))$ClassicalDivisionCore;
 }
}

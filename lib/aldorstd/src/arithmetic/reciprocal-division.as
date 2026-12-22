---- reciprocal-division.as: Lower-bound integer Newton iteration from
---- 89ea1b04 bn_div.h and its reviewed.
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
#library RCore "recip-core.ao"
import from RCore;

+++ Caller-owned, allocation-free reciprocal division configuration.
+++ M supplies every substantial product; it is resolved once per configuration.
+++ Inputs, extents and aliasing obey DivideAlgorithm; high zero padding is valid.
+++ A zero divisor is an error. Empty/single-digit/smaller leaves use classical
+++ division. Ordinary multi-digit inputs do not fall back on failed iteration.
+++ For n physical and s significant divisor digits, A=B^(n+s).
+++ Maintain 0<z<=floor(A/y).
+++ Exact upper divisor prefixes at 1,2,4,... digits control Newton precision.
+++ Newton adds floor(z*(A-y*z)/A); products are exact, with only a whole-digit
+++ downward truncation. Stop when the exact residual is below three divisors;
+++ verify/correct it exactly. Each subsequent n-digit quotient block needs at
+++ most one correction. Reuse the reciprocal for arbitrarily long dividends.
+++ Workspace reserves 9*n+8 digits plus the maximum M workspace over the exact deterministic stage/block queries.
+++ Query using physical lengths; execution uses these exact multiplication
+++ extents even for padded inputs. No monotonicity of M's planner is assumed.
ReciprocalDivision(M:MultiplyAlgorithm):DivideAlgorithm==add {
 import from Nat,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
 inline from Nat,Index,DigitSpan,DigitSpanRW;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 local sizeQuery:(Nat,Nat)->Nat := workspaceSize$ReciprocalCore(M);
 local runScalar:(NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,NewArray(Digit),Index,Nat,Boolean)->() := run!$ReciprocalCore(M);
 workspaceSize(nx:Nat,ny:Nat):Nat==sizeQuery(nx,ny);
 remainderWorkspaceSize(nx:Nat,ny:Nat):Nat==sizeQuery(nx,ny);
 divide!(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  qq:=q pretend Layout;rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  runScalar(qq.data,qq.first,length q,rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w,true);
 }
 divide!(q:NewArray(Digit),qs:Index,nq:Nat,r:NewArray(Digit),rs:Index,nr:Nat,
         x:NewArray(Digit),xs:Index,nx:Nat,y:NewArray(Digit),ys:Index,ny:Nat,
         w:NewArray(Digit),ws:Index,nw:Nat):()==
  runScalar(q,qs,nq,r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw,true);
 remainder!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  runScalar(rr.data,rr.first,0,rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w,false);
 }
}

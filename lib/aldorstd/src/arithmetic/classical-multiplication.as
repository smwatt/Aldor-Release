---- classical-multiplication.as: MiniBigInt's classical rows, over absolute-
---- index generic spans.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- MiniBigInt's classical rows, over absolute-index generic spans.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library DigitArithmeticLib "digit-arithmetic.ao"
import from DigitArithmeticLib;
#library Algorithms "arithmetic-algorithms.ao"
import from Algorithms;
-- The category's documented contracts apply; workspace is unused (extent zero).
ClassicalMultiplication: MultiplyAlgorithm == add {
 import from Index,Digit,Nat,Int,DigitSpan,DigitSpanRW,Boolean,DigitArithmetic,NewArray(Digit);
 inline from Index,Digit,Nat,Int,DigitSpan,DigitSpanRW,DigitArithmetic,NewArray(Digit);
 local rows!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  nx:=length x; ny:=length y; nr:=length r;
  if nx>nr or ny>nr-nx then error "multiply: insufficient extent";
  if not augment? then {
   j:=start r;
   while j<limit r repeat {set!(r,j,0@Digit); j:=next j;}
  }
  overflow:Digit:=0;
  if ny=0 then return overflow;
  ix:=start x; ir:=start r;
  while ix<limit x repeat {
   rowEnd:=ir+(ny pretend Int);
   row:=subspan(r,ir,rowEnd);
   c:=addMul!(row,y,elt(x,ix),0@Digit);
   if augment? then {
    beyond:=add!(subspan(r,rowEnd,limit r),c);
    -- Product < B^nr and old(r) < B^nr, so at most one row overflows.
    if beyond~=0@Digit then overflow:=1;
   }
   else set!(r,rowEnd,c);
   ix:=next ix; ir:=next ir;
  }
  overflow;
 }
 local product!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,augment?:Boolean):Digit == {
  if length(x)<=length(y) then rows!(r,x,y,augment?)
  else rows!(r,y,x,augment?);
 }
 workspaceSize(nx:Nat,ny:Nat):Nat==0;
 addMulWorkspaceSize(nx:Nat,ny:Nat):Nat==0;
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):() == {
  ignore:=product!(r,x,y,false);
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
         y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  ignore:=product!(span(r,rs,rs+(nr pretend Int))@DigitSpanRW,
                    span(x,xs,xs+(nx pretend Int))@DigitSpan,
                    span(y,ys,ys+(ny pretend Int))@DigitSpan,false);
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit == product!(r,x,y,true);
}

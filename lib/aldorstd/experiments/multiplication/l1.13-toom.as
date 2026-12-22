-- Experimental compositional Toom-3. Five products are supplied by M.
#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library Algorithms "arithmetic-algorithms.ao"
#library DA "digit-arithmetic.ao"
import from Algorithms,DA;
+++ One Toom-3 level, with M providing its five subproducts and base cases.
+++ Nest this domain to investigate multiple levels without owning storage.
+++ Require cutoff>=1. Highly unequal operands use M directly.
+++ Mathematical extents/workspace follow MultiplyAlgorithm; storage is caller-owned.
+++ Experimental qualification: current compilers allocate span descriptors.
+++ This prototype does not yet satisfy the prepared zero-allocation requirement.
Toom3Multiplication(M:MultiplyAlgorithm,cutoff:SNat):MultiplyAlgorithm==add {
 import from SNat,SInt,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 inline from SNat,SInt,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 Layout ==> StorageSpanRep(Digit);import from Layout;
 import {NatW__AddChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew);} from Builtin;
 local plus(a:SNat,b:SNat):SNat=={
  (n,ok):=NatW__AddChk(a pretend NatW$MachineNew,b pretend NatW$MachineNew);
  if not(ok pretend Boolean)then error "Toom3: workspace overflow";n pretend SNat;
 }
 local at(i:Index,n:SNat):Index==i+(n pretend SInt);
 local part(x:DigitSpan,s:SNat,n:SNat):DigitSpan==subspan(x,at(start x,s),at(start x,s+n));
 local part(x:DigitSpanRW,s:SNat,n:SNat):DigitSpanRW==subspan(x,at(start x,s),at(start x,s+n));
 local clear!(x:DigitSpanRW):()=={i:=start x;while i<limit x repeat {set!(x,i,0@Digit);i:=next i;}}
 local chunk(x:DigitSpan,k:SNat,m:SNat):DigitSpan=={
  s:=min(length x,k*m);part(x,s,min(m,length(x)-s));
 }
 local base?(nx:SNat,ny:SNat):Boolean==min(nx,ny)<cutoff or max(nx,ny)-min(nx,ny)>min(nx,ny);
 local third(n:SNat):SNat==n quo (3@SingleInteger pretend SNat)+(if n rem (3@SingleInteger pretend SNat)=0 then 0@SNat else 1@SNat);
 -- The existing internal algorithm entry prevents opaque M calls from owning
 -- temporary span records. The mathematical algorithm below uses only spans.
 local multiply!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  setMul!(rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,
          ww.data,ww.first,length w)$M;
 }
 local evaluate!(v:DigitSpanRW,x:DigitSpan,m:SNat,point:SNat,negative?:Boolean):Boolean=={
  clear! v;ignore:=add!(v,chunk(x,0,m),0@Digit);
  if negative? then{
   ignore:=add!(v,chunk(x,1@SNat+1,m),0@Digit);middle:=chunk(x,1,m);
   sign?:Boolean:=compare(coerce(v),middle)<0@SInt;
   if sign? then ignore:=setSub!(v,middle,coerce v,0@Digit)
   else ignore:=sub!(v,middle,0@Digit);
   sign?;
  }else{
   d:=coerce(point)$Digit;
   ignore:=addMul!(v,chunk(x,1,m),d,0@Digit);
   ignore:=addMul!(v,chunk(x,1@SNat+1,m),coerce(point*point)$Digit,0@Digit);
   false;
  }
 }
 if cutoff=0 then error "Toom3: cutoff must be positive";
 workspaceSize(nx:SNat,ny:SNat):SNat=={
  if base?(nx,ny)then return workspaceSize(nx,ny)$M;
  m:=third(max(nx,ny));l:=plus(m,1);p:=plus(l,l);twoM:=plus(m,m);
  -- Five 2*l product slots and two l evaluation slots, plus one reusable
  -- child workspace. Query each distinct physical child shape, not a presumed
  -- monotone bound on an arbitrary supplied algorithm.
  localSize:=plus(plus(p,p),plus(plus(p,p),plus(p,p)));
  lowSize:=workspaceSize(min(m,nx),min(m,ny))$M;
  highSize:=workspaceSize(nx-min(nx,twoM),ny-min(ny,twoM))$M;
  childSize:=max(workspaceSize(l,l)$M,max(lowSize,highSize));
  plus(localSize,childSize);
 }
 addMulWorkspaceSize(nx:SNat,ny:SNat):SNat=={
  if base?(nx,ny)then return addMulWorkspaceSize(nx,ny)$M;
  plus(plus(nx,ny),workspaceSize(nx,ny));
 }
 local product!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  nx:=length x;ny:=length y;
  if nx>length(r)or ny>length(r)-nx or length(w)<workspaceSize(nx,ny)then error "Toom3: insufficient extent";
  if base?(nx,ny)then {multiply!(r,x,y,w);return;}
  m:=third(max(nx,ny));l:=m+1;p:=l+l;
  v0:=part(w,0,p);v1:=part(w,p,p);vm:=part(w,p+p,p);
  v2:=part(w,p+p+p,p);vi:=part(w,p+p+p+p,p);
  ex:=part(w,p+p+p+p+p,l);ey:=part(w,p+p+p+p+p+l,l);
  used:=p+p+p+p+p+p;child:=part(w,used,length(w)-used);
  multiply!(v0,chunk(x,0,m),chunk(y,0,m),child);
  multiply!(vi,chunk(x,1@SNat+1,m),chunk(y,1@SNat+1,m),child);
  ignoreSign:=evaluate!(ex,x,m,1,false);ignoreSign:=evaluate!(ey,y,m,1,false);
  multiply!(v1,coerce ex,coerce ey,child);
  sx:=evaluate!(ex,x,m,1,true);sy:=evaluate!(ey,y,m,1,true);
  multiply!(vm,coerce ex,coerce ey,child);
  ignoreSign:=evaluate!(ex,x,m,1@SNat+1,false);ignoreSign:=evaluate!(ey,y,m,1@SNat+1,false);
  multiply!(v2,coerce ex,coerce ey,child);
  -- P(t)=c0+c1*t+c2*t^2+c3*t^3+c4*t^4. All final ci>=0.
  -- vm := (P(1)-P(-1))/2 = c1+c3, with P(-1)'s sign separate.
  if sx=sy then ignore:=setSub!(vm,coerce v1,coerce vm,0@Digit)
  else ignore:=setAdd!(vm,coerce v1,coerce vm,0@Digit);
  fragment:=shiftDown!(vm,1,0@Digit);if fragment~=0@Digit then error "Toom3: inexact half";
  -- v1 := c2. Each subtraction leaves a nonnegative intermediate.
  ignore:=sub!(v1,coerce vm,0@Digit);ignore:=sub!(v1,coerce v0,0@Digit);ignore:=sub!(v1,coerce vi,0@Digit);
  -- v2 := (P(2)-c0-16*c4)/2 - (c1+c3) - 2*c2 = 3*c3.
  ignore:=sub!(v2,coerce v0,0@Digit);
  ignore:=subMul!(v2,coerce vi,coerce(16@SingleInteger pretend SNat)$Digit,0@Digit);
  fragment:=shiftDown!(v2,1,0@Digit);if fragment~=0@Digit then error "Toom3: inexact half";
  ignore:=sub!(v2,coerce vm,0@Digit);ignore:=subMul!(v2,coerce v1,coerce(1@SNat+1)$Digit,0@Digit);
  remainder:=div!(v2,coerce(3@SingleInteger pretend SNat)$Digit,0@Digit);
  if remainder~=0@Digit then error "Toom3: inexact third";
  ignore:=sub!(vm,coerce v2,0@Digit);
  clear! r;
  k:SNat:=0;while k<(5@SingleInteger pretend SNat)repeat {
   coefficient:=if k=0 then v0 else if k=1 then vm else if k=(1@SNat+1)then v1 else if k=(3@SingleInteger pretend SNat)then v2 else vi;
   count:=significantDigits(coerce coefficient);offset:=k*m;
   if count>0 then{
    if offset>length r or count>length(r)-offset then error "Toom3: coefficient extent";
    carry:=add!(part(r,offset,length(r)-offset),coerce(part(coefficient,0,count)),0@Digit);
    if carry~=0@Digit then error "Toom3: recombination carry";
   }
   k:=k+1;
  }
 }
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  product!(part(r,0,length r),part(x,0,length x),part(y,0,length y),part(w,0,length w));
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:SNat,x:NewArray(Digit),xs:Index,nx:SNat,
         y:NewArray(Digit),ys:Index,ny:SNat,w:NewArray(Digit),ws:Index,nw:SNat):()=={
  product!(span(r,rs,at(rs,nr))@DigitSpanRW,span(x,xs,at(xs,nx))@DigitSpan,
          span(y,ys,at(ys,ny))@DigitSpan,span(w,ws,at(ws,nw))@DigitSpanRW);
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit=={
  nx:=length x;ny:=length y;
  if base?(nx,ny)then return addMul!(r,x,y,w)$M;
  n:=plus(nx,ny);
  if n>length(r)or length(w)<addMulWorkspaceSize(nx,ny)then error "Toom3: insufficient accumulating extent";
  temp:=part(w,0,n);setMul!(temp,x,y,part(w,n,length(w)-n));add!(r,coerce temp,0@Digit);
 }
}

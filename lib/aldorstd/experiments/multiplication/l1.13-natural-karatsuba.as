-- Experimental natural span recursion: same difference-product algorithm/bound.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library Algorithms "arithmetic-algorithms.ao"
#library DA "digit-arithmetic.ao"
#library CM "classical-multiplication.ao"
#library KC "karatsuba-core.ao"
import from Algorithms,DA,CM,KC;
NaturalKaratsuba(cutoff:SNat):MultiplyAlgorithm==add {
 import from SNat,SInt,Index,Digit,Boolean,SingleInteger,DigitSpan,DigitSpanRW,DigitArithmetic,NewArray(Digit);
 inline from SNat,SInt,Index,Digit,DigitSpan,DigitSpanRW,DigitArithmetic,NewArray(Digit),ClassicalMultiplication;
 local at(i:Index,n:SNat):Index==i+(n pretend SInt);
 local part(x:DigitSpan,s:SNat,n:SNat):DigitSpan==subspan(x,at(start x,s),at(start x,s+n));
 local part(x:DigitSpanRW,s:SNat,n:SNat):DigitSpanRW==subspan(x,at(start x,s),at(start x,s+n));
 local clear!(x:DigitSpanRW):()=={i:=start x;while i<limit x repeat {set!(x,i,0@Digit);i:=next i;}}
 -- A small private composition point exposes the concrete classical operation
 -- before the large recursive body is considered by the compiler inliner.
 local leaf!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==setMul!(r,x,y,w)$ClassicalMultiplication;
 if cutoff=0 then error "Karatsuba: cutoff must be positive";
 workspaceSize(nx:SNat,ny:SNat):SNat==workspaceSize(nx,ny,cutoff)$KaratsubaCore;
 addMulWorkspaceSize(nx:SNat,ny:SNat):SNat=={
  if min(nx,ny)<=cutoff then return 0;
  k:=workspaceSize(nx,ny);if nx>max@SNat-ny or nx+ny>max@SNat-k then error "Karatsuba: workspace overflow";
  nx+ny+k;
 }
 -- Every argument is a mathematical view. No private record layout is used.
 local recur!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  nx:=length x;ny:=length y;
  if nx>ny then {recur!(r,y,x,w);return;}
  nr:=nx+ny;
  if nx<=cutoff then {leaf!(r,x,y,part(w,0,0));return;}
  m:=ny quo (1@SNat+1)+ny rem (1@SNat+1);
  if nx<=m then {
   zc:=nx+ny-m;rest:=part(w,zc,length(w)-zc);
   recur!(part(r,0,nx+m),x,part(y,0,m),rest);
   recur!(part(w,0,zc),x,part(y,m,ny-m),rest);
   clear!(part(r,nx+m,ny-m));
   carry:=add!(part(r,m,nr-m),coerce(part(w,0,zc)),0@Digit);
   if carry~=0@Digit then error "Karatsuba: asymmetric carry";
  }else{
   twoM:=m+m;middle:=twoM+1;
   dx:=part(w,middle,m);dy:=part(w,middle+m,m);
   rest:=part(w,middle+twoM,length(w)-middle-twoM);
   recur!(part(r,0,twoM),part(x,0,m),part(y,0,m),rest);
   recur!(part(r,twoM,nr-twoM),part(x,m,nx-m),part(y,m,ny-m),rest);
   xlow:=part(x,0,m);xhigh:=part(x,m,nx-m);
   ylow:=part(y,0,m);yhigh:=part(y,m,ny-m);
   xge:=compare(xhigh,xlow)>=0@SInt;yge:=compare(yhigh,ylow)>=0@SInt;
   if xge then ignore:=setSub!(dx,xhigh,xlow,0@Digit)
   else ignore:=setSub!(dx,xlow,xhigh,0@Digit);
   if yge then ignore:=setSub!(dy,yhigh,ylow,0@Digit)
   else ignore:=setSub!(dy,ylow,yhigh,0@Digit);
   mid:=part(w,0,middle);
   recur!(part(mid,0,twoM),coerce dx,coerce dy,rest);
   set!(mid,at(start mid,twoM),0@Digit);
   z0:=coerce(part(r,0,twoM));z2:=coerce(part(r,twoM,nr-twoM));
   if xge=yge then {
    borrow:=setSub!(mid,z0,coerce mid,0@Digit);
    carry:=add!(mid,z2,0@Digit);
    if carry~=borrow then error "Karatsuba: middle borrow/carry mismatch";
   }else{
    carry:=add!(mid,z0,0@Digit);carry2:=add!(mid,z2,0@Digit);
    if carry~=0@Digit or carry2~=0@Digit then error "Karatsuba: middle overflow";
   }
   carry:=add!(part(r,m,nr-m),coerce(part(mid,0,min(middle,nr-m))),0@Digit);
   if carry~=0@Digit then error "Karatsuba: recombination overflow";
  }
 }
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  nx:=length x;ny:=length y;
  if nx>length(r)or ny>length(r)-nx or length(w)<workspaceSize(nx,ny)then error "Karatsuba: insufficient extent";
  -- Snapshot four bounded views; recursion borrows these immutable descriptors.
  recur!(part(r,0,nx+ny),part(x,0,nx),part(y,0,ny),part(w,0,length w));
  clear!(part(r,nx+ny,length(r)-nx-ny));
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:SNat,x:NewArray(Digit),xs:Index,nx:SNat,
         y:NewArray(Digit),ys:Index,ny:SNat,w:NewArray(Digit),ws:Index,nw:SNat):()=={
  setMul!(span(r,rs,at(rs,nr))@DigitSpanRW,span(x,xs,at(xs,nx))@DigitSpan,
          span(y,ys,at(ys,ny))@DigitSpan,span(w,ws,at(ws,nw))@DigitSpanRW);
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit=={
  if min(length x,length y)<=cutoff then return addMul!(r,x,y,w)$ClassicalMultiplication;
  n:=length(x)+length(y);
  if length(r)<n or length(w)<addMulWorkspaceSize(length x,length y)then error "Karatsuba: insufficient extent";
  temp:=part(w,0,n);setMul!(temp,x,y,part(w,n,length(w)-n));add!(r,coerce temp,0@Digit);
 }
}

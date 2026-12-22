---- ntt-kernel.as: Included implementation: keep concrete field imports
---- visible to the inliner.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Included implementation: keep concrete field imports visible to the inliner.
-- Field values use the verified ordinary word carrier. The private NewArray(F)
-- view has the same Gar length/tail layout as caller-owned NewArray(Digit).
-- It changes neither ownership nor allocation and never interprets field bits.
NTTInterface ==> with {
 MultiplyAlgorithm;
 +++ Plan physical operand extents. Return chunk width, transform length and
 +++ the two coefficient counts. Reject unsupported/overflowing extents.
 plan:(xLength:Nat,yLength:Nat)->(width:Nat,transformLength:Nat,xChunks:Nat,yChunks:Nat);
 +++ In-place ordinary-residue transform for testing/measurement. Require a
 +++ nonempty power-of-two length in the configured root order. Encode/decode
 +++ conversions are included. organization=1 or 2 selects the reference loop.
 transform!:(x:DigitSpanRW,inverse?:Boolean,organization:Nat)->();
 +++ Matched modular latency/throughput controls. op=0 add, 1 subtract, 2
 +++ multiply, 3 butterfly; lanes=1 or 4. Return a decoded checksum.
 modularLoop:(a:Nat,b:Nat,count:Nat,op:Nat,lanes:Nat)->Nat;
}

NTTBody(FIELD,ROOT,ORDER) ==> add {
 F==FIELD;
 import from F,Nat,Int,Index,Digit,Boolean,SingleInteger,NewArray(F),NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 inline from F,Nat,Int,Index,Digit,NewArray(F),NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic;
 Layout ==> StorageSpanRep(Digit);
 import from Layout;
 Bits ==> Bits64$MachineNew;
 import {
  Bits64__And:(Bits,Bits)->Bits;Bits64__Or:(Bits,Bits)->Bits;
  Bits64__ShL:(Bits,NatW$MachineNew)->Bits;Bits64__ShR:(Bits,NatW$MachineNew)->Bits;
  NatW__AddChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew);
  NatW__MulChk:(NatW$MachineNew,NatW$MachineNew)->(NatW$MachineNew,Bits1$MachineNew);
 } from Builtin;
 local oneCount:Nat==1;local twoCount:Nat==oneCount+oneCount;
 local wordWidth:Nat==64@SingleInteger pretend Nat;
 local orderCount:Nat==ORDER@SingleInteger pretend Nat;
 local modulusWord:Nat==modulus$F;
 local at(i:Index,n:Nat):Index==i+(n pretend Int);
 local plus(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__AddChk(a pretend NatW$MachineNew,b pretend NatW$MachineNew);
  if not(ok pretend Boolean) then error "NTT: extent overflow";v pretend Nat;
 }
 local times(a:Nat,b:Nat):Nat=={
  (v,ok):=NatW__MulChk(a pretend NatW$MachineNew,b pretend NatW$MachineNew);
  if not(ok pretend Boolean) then error "NTT: extent overflow";v pretend Nat;
 }
 local left(a:Nat,k:Nat):Nat==Bits64__ShL(a pretend Bits,k pretend NatW$MachineNew) pretend Nat;
 local right(a:Nat,k:Nat):Nat==Bits64__ShR(a pretend Bits,k pretend NatW$MachineNew) pretend Nat;
 local mask(a:Nat,b:Nat):Nat==Bits64__And(a pretend Bits,b pretend Bits) pretend Nat;
 local union(a:Nat,b:Nat):Nat==Bits64__Or(a pretend Bits,b pretend Bits) pretend Nat;
 -- Scalar configuration only. Stage roots follow the C++ reference's powers
 -- of the transform root; there are no hidden owning twiddle arrays.
 local unity:F:=1;
 local rootValue:F==encode(ROOT);
 local inverseRoot:F==inverse rootValue;
 local inverseTwo:F==encode(modulusWord quo twoCount+1);
 plan(nx:Nat,ny:Nat):(Nat,Nat,Nat,Nat)=={
  if nx=0 or ny=0 then return (1,0,0,0);
  bx:=times(nx,wordWidth);bitsY:=times(ny,wordWidth);
  lg:Nat:=0;v:=modulusWord-1;
  while v>1 repeat {v:=v quo twoCount;lg:=lg+1;}
  b:=lg quo twoCount;
  while b>0 repeat {
   a:=bx quo b+(if bx rem b=0 then 0@Nat else 1@Nat);
   c:=bitsY quo b+(if bitsY rem b=0 then 0@Nat else 1@Nat);
   chunks:=plus(a,c)-1;maximum:=left(1,b)-1;
   bound:Nat:=(modulusWord-1) quo min(a,c);
   if maximum<=bound quo maximum then {
    n:Nat:=1;levels:Nat:=0;
    while n<chunks repeat {n:=plus(n,n);levels:=levels+1;}
    if levels>orderCount then error "NTT: unsupported transform extent";
    return (b,n,a,c);
   }
   b:=b-1;
  }
  error "NTT: unsupported coefficient extent";
 }
 workspaceSize(nx:Nat,ny:Nat):Nat=={(b,n,a,c):=plan(nx,ny);plus(plus(n,n),n quo twoCount);}
 addMulWorkspaceSize(nx:Nat,ny:Nat):Nat==if nx=0 or ny=0 then 0 else plus(plus(nx,ny),workspaceSize(nx,ny));
 local reverse!(a:NewArray(F),s:Index,n:Nat):()=={
  j:Nat:=0;i:Nat:=1;
  while i<n repeat {
   bit:=n quo twoCount;
   while j>=bit repeat {j:=j-bit;bit:=bit quo twoCount;}
   j:=j+bit;
   if i<j then {u:=elt(a,at(s,i));set!(a,at(s,i),elt(a,at(s,j)));set!(a,at(s,j),u);}
   i:=i+1;
  }
 }
 local stage1!(a:NewArray(F),s:Index,n:Nat,size:Nat,step:F):()=={
  halfSize:=size quo twoCount;twiddle:F:=unity;j:Nat:=0;
  while j<halfSize repeat {
   if j>0 then twiddle:=twiddle*step;
   k:=j;while k<n repeat {
    u:=elt(a,at(s,k));t:=twiddle*elt(a,at(s,k+halfSize));
    set!(a,at(s,k),u+t);set!(a,at(s,k+halfSize),u-t);k:=k+size;
   }j:=j+1;
  }
 }
 local stage2!(a:NewArray(F),s:Index,n:Nat,size:Nat,step:F):()=={
  halfSize:=size quo twoCount;k:Nat:=0;
  while k<n repeat {
   twiddle:F:=unity;j:Nat:=0;
   while j<halfSize repeat {
    if j>0 then twiddle:=twiddle*step;
    u:=elt(a,at(s,k+j));t:=twiddle*elt(a,at(s,k+j+halfSize));
    set!(a,at(s,k+j),u+t);set!(a,at(s,k+j+halfSize),u-t);j:=j+1;
   }k:=k+size;
  }
 }
 local scale!(a:NewArray(F),s:Index,n:Nat,factor:F):()=={
  i:Nat:=0;while i<n repeat {set!(a,at(s,i),elt(a,at(s,i))*factor);i:=i+1;}
 }
 local fft!(a:NewArray(F),s:Index,n:Nat,inverse?:Boolean,organization:Nat):()=={
  if n=0 then error "NTT: zero transform extent";
  levels:Nat:=0;m:=n;
  while m>1 and m rem twoCount=0 repeat {m:=m quo twoCount;levels:=levels+1;}
  if m~=1 or levels>orderCount or (organization~=1 and organization~=twoCount) then error "NTT: invalid transform parameters";
  reverse!(a,s,n);
  if levels=0 then return;
  finalRoot:F:=if inverse? then inverseRoot else rootValue;rootLevel:=levels;
  while rootLevel<orderCount repeat {finalRoot:=finalRoot*finalRoot;rootLevel:=rootLevel+1;}
  level:Nat:=1;size:Nat:=twoCount;
  while level<=levels repeat {
   step:F:=unity;
   -- The first stage uses only twiddle one, so its stage root is unnecessary.
   if level>1 then {step:=finalRoot;squares:=levels-level;
    while squares>0 repeat {step:=step*step;squares:=squares-1;}}
   if organization=1 then stage1!(a,s,n,size,step) else stage2!(a,s,n,size,step);
   if level<levels then size:=size+size;level:=level+1;
  }
  if inverse? then scale!(a,s,n,power(inverseTwo,levels));
 }
 transform!(x:DigitSpanRW,inverse?:Boolean,organization:Nat):()=={
  xx:=x pretend Layout;a:=xx.data pretend NewArray(F);s:=xx.first;n:=length x;i:Nat:=0;
  while i<n repeat {v:=coerce(elt(xx.data,at(s,i)))$Digit;set!(a,at(s,i),encode(v));i:=i+1;}
  fft!(a,s,n,inverse?,organization);i:=0;
  while i<n repeat {v:=decode elt(a,at(s,i));set!(xx.data,at(s,i),coerce(v)$Digit);i:=i+1;}
 }
 -- Caller-owned roots are reused by all three transforms. Forward DIF
 -- produces bit-reversed frequencies; forward DIT consumes them. DFT^2=N*J,
 -- so the latter yields the reversed convolution. Repacking applies J.
 -- This removes all three permutations and repeated inner-loop twiddle powers.
 local roots!(a:NewArray(F),rs:Index,n:Nat):()=={
  if n<=1 then return;
  levels:Nat:=0;m:=n;while m>1 repeat {m:=m quo twoCount;levels:=levels+1;}
  step:F:=rootValue;while levels<orderCount repeat {step:=step*step;levels:=levels+1;}
  v:F:=unity;i:Nat:=0;halfLength:=n quo twoCount;
  while i<halfLength repeat {set!(a,at(rs,i),v);v:=v*step;i:=i+1;}
 }
 local tableDIF!(a:NewArray(F),s:Index,n:Nat,rs:Index):()=={
  size:=n;
  while size>1 repeat {
   halfSize:=size quo twoCount;stride:=n quo size;k:Nat:=0;
   while k<n repeat {
    j:Nat:=0;rootIndex:Nat:=0;
    while j<halfSize repeat {
     u:=elt(a,at(s,k+j));v:=elt(a,at(s,k+j+halfSize));d:=u-v;
     set!(a,at(s,k+j),u+v);
     if j~=0 then d:=d*elt(a,at(rs,rootIndex));
     set!(a,at(s,k+j+halfSize),d);j:=j+1;rootIndex:=rootIndex+stride;
    }k:=k+size;
   }size:=halfSize;
  }
 }
 local tableDIT!(a:NewArray(F),s:Index,n:Nat,rs:Index):()=={
  size:Nat:=twoCount;
  while size<=n repeat {
   halfSize:=size quo twoCount;stride:=n quo size;k:Nat:=0;
   while k<n repeat {
    j:Nat:=0;rootIndex:Nat:=0;
    while j<halfSize repeat {
     u:=elt(a,at(s,k+j));t:=elt(a,at(s,k+j+halfSize));
     if j~=0 then t:=t*elt(a,at(rs,rootIndex));
     set!(a,at(s,k+j),u+t);set!(a,at(s,k+j+halfSize),u-t);
     j:=j+1;rootIndex:=rootIndex+stride;
    }k:=k+size;
   }if size=n then break;size:=size+size;
  }
 }
 local product!(r:NewArray(Digit),rs:Index,nr:Nat,xArray:NewArray(Digit),xs:Index,nx:Nat,yArray:NewArray(Digit),ysInput:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  x:=span(xArray,xs,at(xs,nx))@DigitSpan;y:=span(yArray,ysInput,at(ysInput,ny))@DigitSpan;needed:=plus(nx,ny);
  if nr<needed then error "NTT: insufficient result";
  (b,n,ac,cc):=plan(nx,ny);
  if nw<plus(plus(n,n),n quo twoCount) then error "NTT: insufficient workspace";
  j:Nat:=0;while j<nr repeat {set!(r,at(rs,j),0@Digit);j:=j+1;}
  if n=0 then return;
  a:=w pretend NewArray(F);ys:=at(ws,n);i:Nat:=0;
  while i<n repeat {
   dx:Nat:=if i<ac then coerce(radixDigit(x,coerce(i)$Index,b))$Digit else 0;
   dy:Nat:=if i<cc then coerce(radixDigit(y,coerce(i)$Index,b))$Digit else 0;
   set!(a,at(ws,i),encode dx);set!(a,at(ys,i),encode dy);i:=i+1;
  }
  rootsStart:=at(ys,n);roots!(a,rootsStart,n);
  tableDIF!(a,ws,n,rootsStart);tableDIF!(a,ys,n,rootsStart);i:=0;
  while i<n repeat {set!(a,at(ws,i),elt(a,at(ws,i))*elt(a,at(ys,i)));i:=i+1;}
  tableDIT!(a,ws,n,rootsStart);
  levels:Nat:=0;m:=n;while m>1 repeat {m:=m quo twoCount;levels:=levels+1;}
  scale!(a,ws,n,power(inverseTwo,levels));
  bits:=times(needed,wordWidth);groups:=bits quo b+(if bits rem b=0 then 0@Nat else 1@Nat);
  chunkMask:=left(1,b)-1;carry:Nat:=0;position:Nat:=0;offset:Nat:=0;i:=0;
  while i<groups repeat {
   coefficient:Nat:=if i<ac+cc-1 then decode elt(a,at(ws,if i=0 then 0@Nat else n-i)) else 0;
   sum:=coefficient+carry;overflow?:Boolean:=sum<coefficient;
   fragment:=mask(sum,chunkMask);carry:=right(sum,b);
   if overflow? then carry:=carry+left(1,wordWidth-b);
   old:=coerce(elt(r,at(rs,position)))$Digit;
   set!(r,at(rs,position),coerce(union(old,left(fragment,offset)))$Digit);
   if offset+b>wordWidth and position+1<needed then {
    set!(r,at(rs,position+1),coerce(right(fragment,wordWidth-offset))$Digit);
   }
   offset:=offset+b;if offset>=wordWidth then {offset:=offset-wordWidth;position:=position+1;}
   i:=i+1;
  }
  if carry~=0 then error "NTT: carry bound invariant";
 }
 setMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()=={
  rr:=r pretend Layout;xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  product!(rr.data,rr.first,length r,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,ww.first,length w);
 }
 setMul!(r:NewArray(Digit),rs:Index,nr:Nat,x:NewArray(Digit),xs:Index,nx:Nat,
         y:NewArray(Digit),ys:Index,ny:Nat,w:NewArray(Digit),ws:Index,nw:Nat):()=={
  product!(r,rs,nr,x,xs,nx,y,ys,ny,w,ws,nw);
 }
 addMul!(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit=={
  if length(x)=0 or length(y)=0 then return 0;
  n:=plus(length x,length y);xx:=x pretend Layout;yy:=y pretend Layout;ww:=w pretend Layout;
  if length(w)<addMulWorkspaceSize(length x,length y) then error "NTT: insufficient accumulating workspace";
  t:=span(ww.data,ww.first,at(ww.first,n))@DigitSpanRW;
  product!(ww.data,ww.first,n,xx.data,xx.first,length x,yy.data,yy.first,length y,ww.data,at(ww.first,n),length(w)-n);
  add!(r,coerce(t),0@Digit);
 }
 modularLoop(a:Nat,b:Nat,count:Nat,op:Nat,lanes:Nat):Nat=={
  x:F:=encode a;y:F:=encode b;one:F:=1;u:F:=x+one;v:F:=u+one;z:F:=v+one;i:Nat:=0;
  if op=0 then while i<count repeat {x:=x+y;if lanes=(4@SingleInteger pretend Nat) then {u:=u+y;v:=v+y;z:=z+y;}i:=i+1;}
  else if op=1 then while i<count repeat {x:=x-y;if lanes=(4@SingleInteger pretend Nat) then {u:=u-y;v:=v-y;z:=z-y;}i:=i+1;}
  else if op=twoCount then while i<count repeat {x:=x*y;if lanes=(4@SingleInteger pretend Nat) then {u:=u*y;v:=v*y;z:=z*y;}i:=i+1;}
  else while i<count repeat {t:=y*x;old:=u;u:=old+t;x:=old-t;i:=i+1;}
  decode(if lanes=(4@SingleInteger pretend Nat) then x+u+v+z else x);
 }
}

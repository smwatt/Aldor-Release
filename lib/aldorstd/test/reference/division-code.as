#include "axllib"
#include "storage.as"
#library Algorithms "arithmetic-algorithms.ao"
#library CD "classical-division.ao"
#library CM "classical-multiplication.ao"
#library KM "karatsuba.ao"
import from Algorithms,CD,CM,KM;
DivisionTest(D:DivideAlgorithm):with {
 size:(Nat,Nat,Boolean)->Nat;
 run!:(DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->();
}==add {
 import from Nat,Boolean;
 inline from D;
 size(nx:Nat,ny:Nat,onlyR:Boolean):Nat==if onlyR then remainderWorkspaceSize(nx,ny)$D else workspaceSize(nx,ny)$D;
 run!(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,onlyR:Boolean):()=={
  if onlyR then remainder!(r,x,y,w)$D else divide!(q,r,x,y,w)$D;
 }
}
import from SingleInteger,Nat,Int,Index,Digit,Boolean,NewArray(Digit),DigitSpan,DigitSpanRW;
inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
DC==ClassicalDivision(ClassicalMultiplication);
DK==ClassicalDivision(KaratsubaMultiplication(32@SingleInteger pretend Nat));
inline from DC,DK;
local configuredK:Boolean:=false;
local sizeQuery:(Nat,Nat,Boolean)->Nat;
local runDivision:(DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->();
export {
 dConfigure:Boolean->();dSize:(Nat,Nat,Boolean)->Nat;
 dArray:Nat->NewArray(Digit);dPut:(NewArray(Digit),Index,Digit)->Digit;
 dGet:(NewArray(Digit),Index)->Digit;
 dRO:(NewArray(Digit),Index,Index)->DigitSpan;
 dRW:(NewArray(Digit),Index,Index)->DigitSpanRW;
 dRun:(DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->();
 dLocal:(NewArray(Digit),Nat,NewArray(Digit),Nat,NewArray(Digit),Nat,NewArray(Digit),Nat,NewArray(Digit),Nat,Boolean)->();
} to Foreign C;
dConfigure(k:Boolean):()=={
 free sizeQuery,runDivision,configuredK;configuredK:=k;
 if k then {sizeQuery:=size$DivisionTest(ClassicalDivision(KaratsubaMultiplication(32@SingleInteger pretend Nat)));runDivision:=run!$DivisionTest(ClassicalDivision(KaratsubaMultiplication(32@SingleInteger pretend Nat)));}
 else {sizeQuery:=size$DivisionTest(ClassicalDivision(ClassicalMultiplication));runDivision:=run!$DivisionTest(ClassicalDivision(ClassicalMultiplication));}
}
dSize(nx:Nat,ny:Nat,r:Boolean):Nat==sizeQuery(nx,ny,r);
dArray(n:Nat):NewArray(Digit)==new n;
dPut(a:NewArray(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
dGet(a:NewArray(Digit),i:Index):Digit==elt(a,i);
dRO(a:NewArray(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
dRW(a:NewArray(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
dRun(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,o:Boolean):()==runDivision(q,r,x,y,w,o);
dLocal(q:NewArray(Digit),nq:Nat,r:NewArray(Digit),nr:Nat,x:NewArray(Digit),nx:Nat,y:NewArray(Digit),ny:Nat,w:NewArray(Digit),nw:Nat,o:Boolean):()=={
 qv:=span(q,4@SingleInteger pretend Index,(nq+4@SingleInteger pretend Nat) pretend Index)@DigitSpanRW;
 rv:=span(r,4@SingleInteger pretend Index,(nr+4@SingleInteger pretend Nat) pretend Index)@DigitSpanRW;
 xv:=span(x,2@SingleInteger pretend Index,(nx+2@SingleInteger pretend Nat) pretend Index)@DigitSpan;
 yv:=span(y,3@SingleInteger pretend Index,(ny+3@SingleInteger pretend Nat) pretend Index)@DigitSpan;
 wv:=span(w,5@SingleInteger pretend Index,(nw+5@SingleInteger pretend Nat) pretend Index)@DigitSpanRW;
 if configuredK then {if o then remainder!(rv,xv,yv,wv)$DK else divide!(qv,rv,xv,yv,wv)$DK;}
 else {if o then remainder!(rv,xv,yv,wv)$DC else divide!(qv,rv,xv,yv,wv)$DC;}
}

-- Thin native inspection/calling entries; no alternative arithmetic API.
#include "axllib"
#include "storage.as"
#library DALib "digit-arithmetic.ao"
#library CMLib "classical-multiplication.ao"
import from DALib,CMLib;
import from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,ClassicalMultiplication;
inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,ClassicalMultiplication;
export {
 digitArray: Nat->NewArray(Digit);
 digitPut: (NewArray(Digit),Index,Digit)->Digit;
 digitGet: (NewArray(Digit),Index)->Digit;
 digitRO: (NewArray(Digit),Index,Index)->DigitSpan;
 digitRW: (NewArray(Digit),Index,Index)->DigitSpanRW;
 digitSig: DigitSpan->Nat;
 digitLen: DigitSpan->Nat;
 digitCmp: (DigitSpan,DigitSpan)->Int;
 digitRadix: (DigitSpan,Index,Nat)->Digit;
 digitAdd: (DigitSpanRW,DigitSpan,DigitSpan,Digit)->Digit;
 digitSub: (DigitSpanRW,DigitSpan,DigitSpan,Digit)->Digit;
 digitInto: (DigitSpanRW,DigitSpan,Digit)->Digit;
 digitFrom: (DigitSpanRW,DigitSpan,Digit)->Digit;
 digitAddOne: (DigitSpanRW,Digit)->Digit;
 digitSubOne: (DigitSpanRW,Digit)->Digit;
 digitSetOne: (DigitSpanRW,DigitSpan,Digit)->Digit;
 digitSetSubOne: (DigitSpanRW,DigitSpan,Digit)->Digit;
 digitMulOne: (DigitSpanRW,Digit,Digit)->Digit;
 digitDivOne: (DigitSpanRW,Digit,Digit)->Digit;
 digitSetRow: (DigitSpanRW,DigitSpan,Digit,Digit)->Digit;
 digitAddRow: (DigitSpanRW,DigitSpan,Digit,Digit)->Digit;
 digitSubRow: (DigitSpanRW,DigitSpan,Digit,Digit)->Digit;
 digitShl: (DigitSpanRW,Nat,Digit)->Digit;
 digitShr: (DigitSpanRW,Nat,Digit)->Digit;
 digitSetShl: (DigitSpanRW,DigitSpan,Nat,Digit)->Digit;
 digitSetShr: (DigitSpanRW,DigitSpan,Nat,Digit)->Digit;
 digitProduct: (DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
 digitAugment: (DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->Digit;
 digitLocalRow: (NewArray(Digit),NewArray(Digit),Index,Index,Index,Index,Digit,Digit)->Digit;
 digitLocalAdd: (NewArray(Digit),NewArray(Digit),NewArray(Digit),Index,Index,Index,Index,Index,Index,Digit)->Digit;
 digitLocalMul: (NewArray(Digit),NewArray(Digit),NewArray(Digit),Index,Index,Index,Index,Index,Index)->();
 digitLocalAug: (NewArray(Digit),NewArray(Digit),NewArray(Digit),Index,Index,Index,Index,Index,Index)->Digit;
} to Foreign C;
digitArray(n:Nat):NewArray(Digit)==new n;
digitPut(a:NewArray(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
digitGet(a:NewArray(Digit),i:Index):Digit==elt(a,i);
digitRO(a:NewArray(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
digitRW(a:NewArray(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
digitSig(x:DigitSpan):Nat==significantDigits x;
digitLen(x:DigitSpan):Nat==bitLength x;
digitCmp(x:DigitSpan,y:DigitSpan):Int==compare(x,y);
digitRadix(x:DigitSpan,p:Index,w:Nat):Digit==radixDigit(x,p,w);
digitAdd(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,c:Digit):Digit==setAdd!(r,x,y,c);
digitSub(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,c:Digit):Digit==setSub!(r,x,y,c);
digitInto(r:DigitSpanRW,x:DigitSpan,c:Digit):Digit==add!(r,x,c);
digitFrom(r:DigitSpanRW,x:DigitSpan,c:Digit):Digit==sub!(r,x,c);
digitAddOne(r:DigitSpanRW,d:Digit):Digit==add!(r,d);
digitSubOne(r:DigitSpanRW,d:Digit):Digit==sub!(r,d);
digitSetOne(r:DigitSpanRW,x:DigitSpan,d:Digit):Digit==setAdd!(r,x,d);
digitSetSubOne(r:DigitSpanRW,x:DigitSpan,d:Digit):Digit==setSub!(r,x,d);
digitMulOne(r:DigitSpanRW,d:Digit,c:Digit):Digit==mul!(r,d,c);
digitDivOne(r:DigitSpanRW,d:Digit,c:Digit):Digit==div!(r,d,c);
digitSetRow(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit==setMul!(r,x,d,c);
digitAddRow(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit==addMul!(r,x,d,c);
digitSubRow(r:DigitSpanRW,x:DigitSpan,d:Digit,c:Digit):Digit==subMul!(r,x,d,c);
digitShl(r:DigitSpanRW,k:Nat,f:Digit):Digit==shiftUp!(r,k,f);
digitShr(r:DigitSpanRW,k:Nat,f:Digit):Digit==shiftDown!(r,k,f);
digitSetShl(r:DigitSpanRW,x:DigitSpan,k:Nat,f:Digit):Digit==setShiftUp!(r,x,k,f);
digitSetShr(r:DigitSpanRW,x:DigitSpan,k:Nat,f:Digit):Digit==setShiftDown!(r,x,k,f);
digitProduct(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==setMul!(r,x,y,w);
digitAugment(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):Digit==addMul!(r,x,y,w);
-- Local checked construction/subspans must disappear in optimized kernels.
digitLocalRow(r:NewArray(Digit),x:NewArray(Digit),rs:Index,rl:Index,xs:Index,xl:Index,d:Digit,c:Digit):Digit== {
 rw:DigitSpanRW:=span(r); ro:DigitSpan:=span(x);
 addMul!(subspan(rw,rs,rl),subspan(ro,xs,xl),d,c);
}
digitLocalAdd(r:NewArray(Digit),x:NewArray(Digit),y:NewArray(Digit),rs:Index,rl:Index,xs:Index,xl:Index,ys:Index,yl:Index,c:Digit):Digit== {
 rw:DigitSpanRW:=span(r); xr:DigitSpan:=span(x); yr:DigitSpan:=span(y);
 setAdd!(subspan(rw,rs,rl),subspan(xr,xs,xl),subspan(yr,ys,yl),c);
}
digitLocalMul(r:NewArray(Digit),x:NewArray(Digit),y:NewArray(Digit),rs:Index,rl:Index,xs:Index,xl:Index,ys:Index,yl:Index):()== {
 rw:DigitSpanRW:=span(r); xr:DigitSpan:=span(x); yr:DigitSpan:=span(y);
 setMul!(subspan(rw,rs,rl),subspan(xr,xs,xl),subspan(yr,ys,yl),subspan(rw,start rw,start rw));
}
digitLocalAug(r:NewArray(Digit),x:NewArray(Digit),y:NewArray(Digit),rs:Index,rl:Index,xs:Index,xl:Index,ys:Index,yl:Index):Digit== {
 rw:DigitSpanRW:=span(r); xr:DigitSpan:=span(x); yr:DigitSpan:=span(y);
 addMul!(subspan(rw,rs,rl),subspan(xr,xs,xl),subspan(yr,ys,yl),subspan(rw,start rw,start rw));
}

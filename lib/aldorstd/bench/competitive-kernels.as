-- Prepared algorithms use installed archives, not libdev objects.
#include "aldorstd"
import from Integer,SNat,SInt,Index,Digit,Boolean,SingleInteger,DigitSpan,DigitSpanRW,Array(Digit),DigitArithmetic;
inline from Integer,SNat,SInt,Index,Digit,DigitSpan,DigitSpanRW,Array(Digit),DigitArithmetic;
M==HybridMultiplication(32@SNat,48@SNat,16384@SNat);
D==HybridDivision(M,8192@SNat,16384@SNat);
export {
 kArray:SNat->Array(Digit);kPut:(Array(Digit),Index,Digit)->Digit;
 kGet:(Array(Digit),Index)->Digit;
 kRO:(Array(Digit),Index,Index)->DigitSpan;kRW:(Array(Digit),Index,Index)->DigitSpanRW;
 kMulSize:(SNat,SNat)->SNat;kDivSize:(SNat,SNat)->SNat;
 kRun:(SingleInteger,DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Digit)->Digit;
 kBits:(Integer,SNat,SNat)->SNat;
 kFrom:(Boolean,Arr$MachineNew,SNat)->Integer;
 kWrite:(Arr$MachineNew,SNat,Integer)->(Boolean,SNat);
 kWords:SNat->Array(SNat);kWordPut:(Array(SNat),Index,SNat)->SNat;
 kFromDigits:(SNat,Array(SNat))->Integer;
 kToDigits:(Integer,SNat)->Array(SNat);kLength:Array(SNat)->SNat;
 kImmediate:Integer->Boolean;
 kBitLength:Integer->SNat;
 kRows:(SingleInteger,DigitSpanRW,DigitSpan,Digit,SNat)->Digit;
 kPlan:(SNat,SNat)->(SNat,SNat,SNat,SNat);
}to Foreign C;
kArray(n:SNat):Array(Digit)==new n;
kPut(a:Array(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
kGet(a:Array(Digit),i:Index):Digit==elt(a,i);
kRO(a:Array(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
kRW(a:Array(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
kMulSize(n:SNat,m:SNat):SNat==workspaceSize(n,m)$M;
kDivSize(n:SNat,m:SNat):SNat==workspaceSize(n,m)$D;
kRun(op:SingleInteger,r:DigitSpanRW,q:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,d:Digit):Digit=={
 if op=0 then return setAdd!(r,x,y,0@Digit);
 if op=1 then return setSub!(r,x,y,0@Digit);
 if op=2 then setMul!(r,x,y,w)$M;
 else if op=5 then divide!(q,r,x,y,w)$D;
 else if op=30 then return addMul!(r,x,d,0@Digit);
 else if op=31 then return setMul!(r,x,d,0@Digit);
 else if op=32 then return subMul!(r,x,d,0@Digit);
 0@Digit;
}
kBits(x:Integer,s:SNat,n:SNat):SNat==bits(x,s,n);
#library Core "integer-core.ao"
#include "aldorstd-internal/integer-rep.as"
import from Core;
kFrom(neg:Boolean,a:Arr$MachineNew,n:SNat):Integer==fromU16(neg,a,n)$IntegerCore pretend Integer;
kWrite(a:Arr$MachineNew,n:SNat,x:Integer):(Boolean,SNat)==writeU16!(a,n,x pretend BValue)$IntegerCore;
import from Array(SNat);inline from Array(SNat);
kWords(n:SNat):Array(SNat)==new n;
kWordPut(a:Array(SNat),i:Index,v:SNat):SNat==set!(a,i,v);
kFromDigits(radix:SNat,a:Array(SNat)):Integer==fromDigits(radix,a);
kToDigits(x:Integer,radix:SNat):Array(SNat)==toDdigits(x,radix);
kLength(a:Array(SNat)):SNat==length a;
kImmediate(x:Integer):Boolean==IsBoxIData(x pretend BValue) pretend Boolean;
kBitLength(x:Integer):SNat==bitLength x;
kRows(op:SingleInteger,r:DigitSpanRW,x:DigitSpan,d:Digit,n:SNat):Digit=={
 i:SNat:=0;c:Digit:=0@Digit;
 if op=30 then while i<n repeat {c:=addMul!(r,x,d,0@Digit);i:=i+1;}
 else if op=32 then while i<n repeat {c:=subMul!(r,x,d,0@Digit);i:=i+1;}
 else while i<n repeat {c:=setMul!(r,x,d,0@Digit);i:=i+1;}
 c;
}
kPlan(n:SNat,m:SNat):(SNat,SNat,SNat,SNat)==plan(n,m)$NTTMultiplication;

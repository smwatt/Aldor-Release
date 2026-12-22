-- Runtime-input installed-library client, compiled separately from providers.
#include "aldorstd"
import from Integer,SNat,SInt,Index,Digit,Boolean,SingleInteger,DigitSpan,DigitSpanRW,Array(Digit),Array(SNat),DigitArithmetic;
inline from Integer,SNat,SInt,Index,Digit,DigitSpan,DigitSpanRW,Array(Digit),Array(SNat),DigitArithmetic;
BenchmarkKaratsuba==KaratsubaMultiplication(32@SingleInteger pretend SNat);
BenchmarkDivision==ClassicalDivision(ClassicalMultiplication);

local multiply:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
local mulSize:(SNat,SNat)->SNat;
export {
 bConfigure:SNat->();bMulSize:(SNat,SNat)->SNat;
 bArray:SNat->Array(Digit);bPut:(Array(Digit),Index,Digit)->Digit;
 bGet:(Array(Digit),Index)->Digit;
 bRO:(Array(Digit),Index,Index)->DigitSpan;bRW:(Array(Digit),Index,Index)->DigitSpanRW;
 bRow:(DigitSpanRW,DigitSpan,Digit)->Digit;
 bMul:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
 bDivSize:(SNat,SNat)->SNat;
 bDiv:(DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
 bWords:SNat->Array(SNat);bWordPut:(Array(SNat),Index,SNat)->SNat;
 bFrom:Array(SNat)->Integer;bSmall:SInt->Integer;
 bAdd:(Integer,Integer)->Integer;bSub:(Integer,Integer)->Integer;
 bTimes:(Integer,Integer)->Integer;bQuo:(Integer,Integer)->Integer;
 bBits:(Integer,SNat,SNat)->SNat;bCmp:(Integer,Integer)->SInt;
 bRadix:Integer->Array(SNat);bLength:Array(SNat)->SNat;
 bBack:Array(SNat)->Integer;
 bImmediate:(Integer,Integer,SNat,Boolean)->Integer;
}to Foreign C;
bConfigure(id:SNat):()=={free multiply,mulSize;
 if id=0 then {multiply:=setMul!$ClassicalMultiplication;mulSize:=workspaceSize$ClassicalMultiplication;}
 else if id=1 then {multiply:=setMul!$BenchmarkKaratsuba;mulSize:=workspaceSize$BenchmarkKaratsuba;}
 else {multiply:=setMul!$NTTMultiplication;mulSize:=workspaceSize$NTTMultiplication;}
}
bMulSize(n:SNat,m:SNat):SNat==mulSize(n,m);
bArray(n:SNat):Array(Digit)==new n;
bPut(a:Array(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
bGet(a:Array(Digit),i:Index):Digit==elt(a,i);
bRO(a:Array(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
bRW(a:Array(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
bRow(r:DigitSpanRW,x:DigitSpan,d:Digit):Digit==addMul!(r,x,d,0@Digit);
bMul(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==multiply(r,x,y,w);
bDivSize(n:SNat,m:SNat):SNat==workspaceSize(n,m)$BenchmarkDivision;
bDiv(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==divide!(q,r,x,y,w)$BenchmarkDivision;
bWords(n:SNat):Array(SNat)==new n;
bWordPut(a:Array(SNat),i:Index,d:SNat):SNat==set!(a,i,d);
bFrom(a:Array(SNat)):Integer==fromDigits(0@SNat,a);
bSmall(x:SInt):Integer==coerce x;
bAdd(x:Integer,y:Integer):Integer==x+y;
bSub(x:Integer,y:Integer):Integer==x-y;
bTimes(x:Integer,y:Integer):Integer==x*y;
bQuo(x:Integer,y:Integer):Integer==x quo y;
bBits(x:Integer,s:SNat,n:SNat):SNat==bits(x,s,n);
bCmp(x:Integer,y:Integer):SInt==compare(x,y);
bRadix(x:Integer):Array(SNat)==toDdigits(x,10000000000000000000@SNat);
bLength(a:Array(SNat)):SNat==length a;
bBack(a:Array(SNat)):Integer==fromDigits(10000000000000000000@SNat,a);
bImmediate(x:Integer,y:Integer,n:SNat,mul?:Boolean):Integer=={
 i:SNat:=0;while i<n repeat {x:=(if mul? then x*y else x+y);i:=i+1;}x;
}

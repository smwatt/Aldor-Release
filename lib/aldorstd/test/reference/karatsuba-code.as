#include "axllib"
#include "storage.as"
#library KMLib "karatsuba.ao"
#library CMLib "classical-multiplication.ao"
#library Algorithms "arithmetic-algorithms.ao"
import from KMLib,CMLib,Algorithms;
-- The same client is instantiated with classical and configured Karatsuba.
MultiplyTest(M:MultiplyAlgorithm):with {
 size:(Nat,Nat,Boolean)->Nat;
 run:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->Digit;
}==add {
 import from Nat,Digit,Boolean;
 inline from M;
 size(nx:Nat,ny:Nat,augment?:Boolean):Nat==if augment? then addMulWorkspaceSize(nx,ny)$M else workspaceSize(nx,ny)$M;
 run(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,augment?:Boolean):Digit=={
  if augment? then addMul!(r,x,y,w)$M else {setMul!(r,x,y,w)$M;0@Digit;}
 }
}
import from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW,Boolean;
inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
local sizeQuery:(Nat,Nat,Boolean)->Nat;
local runProduct:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->Digit;
export {
 kConfigure:Nat->();
 kArray:Nat->NewArray(Digit); kPut:(NewArray(Digit),Index,Digit)->Digit;
 kGet:(NewArray(Digit),Index)->Digit;
 kRO:(NewArray(Digit),Index,Index)->DigitSpan;
 kRW:(NewArray(Digit),Index,Index)->DigitSpanRW;
 kSize:(Nat,Nat,Boolean)->Nat;
 kProduct:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW,Boolean)->Digit;
} to Foreign C;
kConfigure(c:Nat):()=={
 free sizeQuery,runProduct;
 if c=0 then {sizeQuery:=size$MultiplyTest(ClassicalMultiplication);runProduct:=run$MultiplyTest(ClassicalMultiplication);}
 else {sizeQuery:=size$MultiplyTest(KaratsubaMultiplication(c));runProduct:=run$MultiplyTest(KaratsubaMultiplication(c));}
}
kArray(n:Nat):NewArray(Digit)==new n;
kPut(a:NewArray(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
kGet(a:NewArray(Digit),i:Index):Digit==elt(a,i);
kRO(a:NewArray(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
kRW(a:NewArray(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
kSize(x:Nat,y:Nat,aug:Boolean):Nat==sizeQuery(x,y,aug);
kProduct(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW,aug:Boolean):Digit==runProduct(r,x,y,w,aug);

#include "axllib"
#include "storage.as"
#library Params "radix-parameters.ao"
#library Radices "radix-conversion.ao"
import from Params,Radices;
RadixTest(A:RadixAlgorithm):with {
 capacity:(Boolean,Nat,Nat)->Nat;
 workspace:(Boolean,Nat,Nat,Nat)->Nat;
 run!:(Boolean,DigitSpanRW,DigitSpan,Nat,DigitSpanRW)->Nat;
}==add {
 import from Boolean;
 inline from A;
 capacity(into?:Boolean,n:Nat,b:Nat):Nat==if into? then toNativeCapacity(n,b)$A else fromNativeCapacity(n,b)$A;
 workspace(into?:Boolean,n:Nat,h:Nat,b:Nat):Nat==if into? then toNativeWorkspaceSize(n,b)$A else fromNativeWorkspaceSize(n,h,b)$A;
 run!(into?:Boolean,r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat==if into? then toNative!(r,x,b,w)$A else fromNative!(r,x,b,w)$A;
}
import from Nat,Int,Index,Digit,Boolean,SingleInteger,NewArray(Digit),DigitSpan,DigitSpanRW,RadixParameters;
inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
local sizeQuery:(Boolean,Nat,Nat)->Nat;
local workspaceQuery:(Boolean,Nat,Nat,Nat)->Nat;
local runConversion:(Boolean,DigitSpanRW,DigitSpan,Nat,DigitSpanRW)->Nat;
export {
 rConfigure:()->();rGrouping:Nat->(Nat,Nat,Nat);
 rInfo:Nat->(Nat,Nat,Nat,Nat);
 rCapacity:(Boolean,Nat,Nat)->Nat;
 rWorkspace:(Boolean,Nat,Nat,Nat)->Nat;
 rArray:Nat->NewArray(Digit);rPut:(NewArray(Digit),Index,Digit)->Digit;
 rGet:(NewArray(Digit),Index)->Digit;
 rRO:(NewArray(Digit),Index,Index)->DigitSpan;
 rRW:(NewArray(Digit),Index,Index)->DigitSpanRW;
 rRun:(Boolean,DigitSpanRW,DigitSpan,Nat,DigitSpanRW)->Nat;
 rAdd:(Nat,Nat)->Nat;rMul:(Nat,Nat)->Nat;
 rStorage:Nat->Nat;
} to Foreign C;
rConfigure():()=={
 free sizeQuery,workspaceQuery,runConversion;
 sizeQuery:=capacity$RadixTest(ClassicalRadixConversion);
 workspaceQuery:=workspace$RadixTest(ClassicalRadixConversion);
 runConversion:=run!$RadixTest(ClassicalRadixConversion);
}
rGrouping(b:Nat):(Nat,Nat,Nat)=={
 (p,d,f,bits,ell,upper):=grouping(b)$RadixParameters;(p,d,if f then 1@Nat else 0@Nat);
}
rInfo(b:Nat):(Nat,Nat,Nat,Nat)=={
 (d,f,bits,ell,upper):=radixInfo(b)$RadixParameters;
 (if f then 1@Nat else 0@Nat,bits,ell,upper);
}
rCapacity(into?:Boolean,n:Nat,b:Nat):Nat==sizeQuery(into?,n,b);
rWorkspace(into?:Boolean,n:Nat,h:Nat,b:Nat):Nat==workspaceQuery(into?,n,h,b);
rArray(n:Nat):NewArray(Digit)==new n;
rPut(a:NewArray(Digit),i:Index,d:Digit):Digit==set!(a,i,d);
rGet(a:NewArray(Digit),i:Index):Digit==elt(a,i);
rRO(a:NewArray(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
rRW(a:NewArray(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
rRun(into?:Boolean,r:DigitSpanRW,x:DigitSpan,b:Nat,w:DigitSpanRW):Nat==runConversion(into?,r,x,b,w);
rAdd(a:Nat,b:Nat):Nat==checkedAdd(a,b);
rMul(a:Nat,b:Nat):Nat==checkedMul(a,b);
rStorage(n:Nat):Nat==storageSize(n);
#include "span-rep.as"
#library RadixArithmetic "digit-arithmetic.ao"
import from RadixArithmetic;
import from DigitArithmetic;
export {rReciprocal:Nat->(Nat,Nat);
 rFixedDivide:(DigitSpanRW,Boolean,Nat,Nat,Nat,Nat)->Nat;} to Foreign C;
rReciprocal(d:Nat):(Nat,Nat)==reciprocal(d)$ClassicalRadixCore;
rFixedDivide(r:DigitSpanRW,fast?:Boolean,d:Nat,rin:Nat,zl:Nat,zh:Nat):Nat=={
 Layout==>StorageSpanRep(Digit);import from Layout;
 if not fast? then coerce(div!(r,coerce(d)$Digit,coerce(rin)$Digit))$Digit;
 else {rr:=r pretend Layout;divideReciprocal!(rr.data,rr.first,length r,d,rin,zl,zh)$ClassicalRadixCore;}
}
export {rFixedRaw:(NewArray(Digit),Index,Nat,Boolean,Nat,Nat,Nat,Nat)->Nat;} to Foreign C;
rFixedRaw(a:NewArray(Digit),s:Index,n:Nat,fast?:Boolean,d:Nat,rin:Nat,zl:Nat,zh:Nat):Nat=={
 inline from DigitArithmetic;
 if fast? then divideReciprocal!(a,s,n,d,rin,zl,zh)$ClassicalRadixCore;
 else coerce(div!(span(a,s,s+(n pretend Int))@DigitSpanRW,coerce(d)$Digit,coerce(rin)$Digit))$Digit;
}

#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew,MiniBigInt,Digit,Index,DigitSpan,MutableDigitSpan;
export { b417Make:(Bool,NatW,Arr)->Box; b417Small:IntW->Box;
 b417Words:(NatW,NatW)->Box;
 b417Add:(Box,Box)->Box; b417Mul:(Box,Box)->Box; b417Count:Box->NatW;
 b417Digit:(Box,NatW)->NatW; b417Neg:Box->Bool;
 b7New:NatW->MutableDigitSpan;b7Read:MutableDigitSpan->DigitSpan;
 b7Get:(MutableDigitSpan,NatW)->NatW;b7Put:(MutableDigitSpan,NatW,NatW)->();
 b7Sub:(MutableDigitSpan,NatW,NatW)->MutableDigitSpan;
 b7Row:(MutableDigitSpan,NatW,DigitSpan)->NatW;
 b7Set:(MutableDigitSpan,DigitSpan,DigitSpan)->();
 b7Aug:(MutableDigitSpan,DigitSpan,DigitSpan)->NatW; } to Foreign C;
b417Make(s:Bool,n:NatW,a:Arr):Box==fromDigits(s,a,fromRaw(n)$Index) pretend Box;
b417Small(x:IntW):Box==fromIntW(x) pretend Box;
b417Words(hi:NatW,lo:NatW):Box==fromDoubleWord(hi,lo) pretend Box;
b417Add(a:Box,b:Box):Box==((a pretend MiniBigInt)+(b pretend MiniBigInt)) pretend Box;
b417Mul(a:Box,b:Box):Box==((a pretend MiniBigInt)*(b pretend MiniBigInt)) pretend Box;
b417Count(a:Box):NatW==raw(nDigits(a pretend MiniBigInt))$Index;
b417Digit(a:Box,i:NatW):NatW==raw(getDigit(a pretend MiniBigInt,fromRaw(i)$Index))$Digit;
b417Neg(a:Box):Bool==negative?(a pretend MiniBigInt);
b7New(n:NatW):MutableDigitSpan==new(fromRaw(n)$Index)$MutableDigitSpan;
b7Read(r:MutableDigitSpan):DigitSpan==readOnly(r);
b7Get(r:MutableDigitSpan,i:NatW):NatW==raw(getDigit(r,fromRaw(i)$Index))$Digit;
b7Put(r:MutableDigitSpan,i:NatW,d:NatW):()==putDigit!(r,fromRaw(i)$Index,fromRaw(d)$Digit);
b7Sub(r:MutableDigitSpan,i:NatW,n:NatW):MutableDigitSpan==subspan(r,fromRaw(i)$Index,fromRaw(n)$Index);
b7Row(r:MutableDigitSpan,x:NatW,y:DigitSpan):NatW==raw(setAddSMul!(r,fromRaw(x)$Digit,y))$Digit;
b7Set(r:MutableDigitSpan,x:DigitSpan,y:DigitSpan):()==setMul!(r,x,y);
b7Aug(r:MutableDigitSpan,x:DigitSpan,y:DigitSpan):NatW==raw(augAddMul!(r,x,y))$Digit;

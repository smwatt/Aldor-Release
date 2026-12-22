#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew, MiniBigInt, Digit, Index;
export { b417Make: (Bool,NatW,Arr)->Box; b417Small:IntW->Box;
 b417Add:(Box,Box)->Box; b417Count:Box->NatW; b417Digit:(Box,NatW)->NatW;
 b417Neg:Box->Bool; } to Foreign C;
b417Make(s:Bool,n:NatW,a:Arr):Box==fromDigits(s,a,fromRaw(n)$Index) pretend Box;
b417Small(x:IntW):Box==fromIntW(x) pretend Box;
b417Add(a:Box,b:Box):Box==((a pretend MiniBigInt)+(b pretend MiniBigInt)) pretend Box;
b417Count(a:Box):NatW==raw(nDigits(a pretend MiniBigInt))$Index;
b417Digit(a:Box,i:NatW):NatW==raw(getDigit(a pretend MiniBigInt,fromRaw(i)$Index))$Digit;
b417Neg(a:Box):Bool==negative?(a pretend MiniBigInt);

-- New measurement client; preserved MiniBigInt sources/tests stay unchanged.
#include "axllib"
#library Mini "mini-bigint.ao"
import from Mini,MachineNew,MiniBigInt,SingleInteger;
import MachineNewScalarOperations from Builtin;
inline from MiniBigInt;
export {
 miniSigned:IntW->MiniBigInt;
 miniAdd:(MiniBigInt,MiniBigInt)->MiniBigInt;
 miniMul:(MiniBigInt,MiniBigInt)->MiniBigInt;
 miniImmediate:(IntW,NatW)->MiniBigInt;
} to Foreign C;
miniSigned(x:IntW):MiniBigInt==fromIntW x;
miniAdd(x:MiniBigInt,y:MiniBigInt):MiniBigInt==x+y;
miniMul(x:MiniBigInt,y:MiniBigInt):MiniBigInt==x*y;
miniImmediate(seed:IntW,n:NatW):MiniBigInt=={
 x:=fromIntW seed;one:=fromIntW(IntW__One());i:=NatW__Zero();
 while NatW__LT(i,n) pretend Bool repeat {x:=(x+one)*one+fromIntW(IntW__Neg(IntW__One()));i:=NatW__Add(i,NatW__One());}x;
}
#library Core "mini-core.ao"
#library NewBig "new-integer.ao"
#library NewIndexes "index-digit.ao"
#library Fixed "fixed-integer.ao"
import from Core,NewBig,NewIndexes,Fixed;
export {miniMatches:(MiniBigInt,NewInteger)->Bool;} to Foreign C;
miniMatches(x:MiniBigInt,y:NewInteger):Bool=={
 if negative?(x)$MiniBigInt ~= (negative?(y)$NewInteger pretend Bool) then return false;
 n:=raw(nDigits(x)$MiniBigInt)$(Index$Core);i:=NatW__Zero();
 if NatW__GT(bitLength(y)$NewInteger pretend NatW,NatW__Mul(n,64@SingleInteger pretend NatW)) pretend Bool then return false;
 while NatW__LT(i,n) pretend Bool repeat {
  a:=raw(getDigit(x,fromRaw(i)$(Index$Core))$MiniBigInt)$(Digit$Core);
  b:=radixDigit(y,i pretend (Index$NewIndexes),64@SingleInteger pretend (Nat$Fixed))$NewInteger pretend NatW;
  if NatW__NE(a,b) pretend Bool then return false;i:=NatW__Add(i,NatW__One());
 }
 true;
}

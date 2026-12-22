#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Provider "integer-provider.ao"
import from Provider,MachineNew;
#include "integer-provider.inc"
import from HostInteger,Digit,Index;
import MachineNewScalarOperations from Builtin;
import MachineNewHostOperations from Builtin;
bool1(x:Bits1):Boolean==(x pretend Bool) pretend Boolean;
assert(~Host__HasNativeIntegers());
minimum:=fromIntW(IntW__MinVal());
minusOne:=fromIntW(IntW__Neg(IntW__One()));
positive:=minimum*minusOne;
square:=positive*positive;
assert(bool1(NatW__EQ(raw(nDigits(square))$Index,NatW__Add(NatW__One(),NatW__One()))));
assert(bool1(NatW__EQ(raw(getDigit(square,0$Index))$Digit,NatW__Zero())));
assert(~negative?(square));
cancel:=positive+minimum;
assert(bool1(NatW__EQ(raw(nDigits(cancel))$Index,NatW__Zero())));

#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew, MiniBigInt, Digit, Index, SingleInteger;
import MachineNewScalarOperations from Builtin;

-- Only a runnable timing smoke; no comparative performance claim.
x := fromIntW(IntW__One());
y := fromIntW(IntW__Add(IntW__One(),IntW__One()));
for i in 1..100000 repeat x := x+y;
expected: SingleInteger := 200001;
if not (NatW__EQ(raw(getDigit(x,0$Index))$Digit,expected pretend NatW) pretend Bool) then
    error "benchmark checksum";
print << "PASS bench: 100000 additions; checksum 200001" << newline;

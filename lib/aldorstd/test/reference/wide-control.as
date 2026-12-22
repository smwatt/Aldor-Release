-- The same value and primitive operations work through a direct function.
#include "axllib"
U ==> Int128$MachineNew;
import {
    Int128__MinVal: () -> U;
    Int128__IsZero: U -> Bits1$MachineNew;
} from Builtin;
minimum(): U == Int128__MinVal();
zero?(x: U): Boolean == Int128__IsZero(x) pretend Boolean;
if zero?(minimum()) then error "raw wide control";
print << "PASS wide control: minimum is nonzero" << newline;

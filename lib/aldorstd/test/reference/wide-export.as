-- Compiler referral: C generation rejects a raw, top-level wide constant.
#include "axllib"
U ==> Int128$MachineNew;
import {
    Int128__MinVal: () -> U;
    Int128__IsZero: U -> Bits1$MachineNew;
} from Builtin;
minimum: U == Int128__MinVal();
zero?(x: U): Boolean == Int128__IsZero(x) pretend Boolean;
if zero?(minimum) then error "wide constant lost";
print << "PASS wide export: minimum is nonzero" << newline;

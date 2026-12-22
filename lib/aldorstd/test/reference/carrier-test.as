-- Withdrawn referral: this ordinary-map experiment does not use the required
-- fixed-width packed convention. Retained only as historical evidence.
-- Active corrected reproduction: packed-dom.as.
#include "axllib"
Wrapped128: with {
    minimum: %;
    zero?: % -> Boolean;
} == add {
    Rep == Int128$MachineNew;
    import {
        Int128__MinVal: () -> Rep;
        Int128__IsZero: Rep -> Bits1$MachineNew;
    } from Builtin;
    minimum: % == per Int128__MinVal();
    zero?(x: %): Boolean == Int128__IsZero(rep x) pretend Boolean;
}
import from Boolean;
import {
    Int128__MinVal: () -> Int128$MachineNew;
    Int128__IsZero: Int128$MachineNew -> Bits1$MachineNew;
} from Builtin;
rawZero?: Boolean == Int128__IsZero(Int128__MinVal()) pretend Boolean;
wrappedZero?: Boolean == zero?(minimum$Wrapped128)$Wrapped128;
print << "raw zero? " << rawZero? << newline;
print << "wrapped zero? " << wrappedZero? << newline;
if rawZero? or wrappedZero? then {
    print << "FAIL carrier: Int128 minimum was lost" << newline;
    error "carrier regression";
}
print << "PASS carrier: raw and wrapped minimum are nonzero" << newline;

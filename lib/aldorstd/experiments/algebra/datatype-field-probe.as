-- Deliberately tests the actual public constant/signature semantics on a
-- DataType, not a function-valued surrogate for constants. The earlier
-- AS2.1 compiler constant probes may still block this qualification.
#include "aldorstd"
#library AlgebraTypes "algebra-types.ao"
import from Bool;

F2: DataType with Field$AlgebraTypes == add {
    Rep == Bits1$MachineNew;
    import {
        Bits1__Zero: () -> Rep;
        Bits1__Ones: () -> Rep;
        Bits1__Xor: (Rep, Rep) -> Rep;
        Bits1__And: (Rep, Rep) -> Rep;
        Bits1__EQ: (Rep, Rep) -> Bits1$MachineNew;
    } from Builtin;
    0: % == per Bits1__Zero();
    1: % == per Bits1__Ones();
    (x: %) = (y: %): Bool == Bits1__EQ(rep x, rep y) pretend Bool;
    (x: %) ~= (y: %): Bool == not (x = y);
    zero?(x: %): Bool == x = 0;
    (x: %) + (y: %): % == per Bits1__Xor(rep x, rep y);
    (x: %) - (y: %): % == x + y;
    -(x: %): % == x;
    (x: %) * (y: %): % == per Bits1__And(rep x, rep y);
    inverse(x: %): % == {
        if zero? x then error "F2: inverse of zero";
        x;
    }
    (x: %) / (y: %): % == x * inverse y;
}

twice(T: DataType with Ring$AlgebraTypes, x: T): T == x+x;
import from F2;
if not (F2 has Field$AlgebraTypes) then error "DataType membership";
if twice(F2, 1@F2) ~= 0@F2 then error "DataType generic exact arithmetic";
print << "PASS DataType field probe" << newline;

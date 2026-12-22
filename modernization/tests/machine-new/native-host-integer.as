-- B41.7a explicitly selected Lisp/Guile provider. Every value is a native host
-- integer. There is no Aldor fixnum test, Box classification or digit array.
-- Machine.Ptr is an explicit opaque Foreign boundary, not integer arithmetic.
#include "axllib"
import from MachineNew;
NativeHostInteger: with {
    fromIntW: IntW -> %;
    +: (%,%) -> %;
    *: (%,%) -> %;
} == add {
    Rep == Ptr$Machine;
    P ==> Ptr$Machine;
    import { hostIntegerFromIntW: IntW -> P;
             +: (P,P) -> P;
             *: (P,P) -> P; } from Foreign Lisp;
    fromIntW(x: IntW): % == per hostIntegerFromIntW(x);
    (a: %) + (b: %): % == per((rep a)+(rep b));
    (a: %) * (b: %): % == per((rep a)*(rep b));
}

providerNative?(): Bool == {import {BoolTrue: () -> Bool;} from Builtin;BoolTrue();}

providerGmp?(): Bool == {import {BoolFalse: () -> Bool;} from Builtin;BoolFalse();}

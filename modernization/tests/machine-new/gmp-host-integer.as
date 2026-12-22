-- B41.7a focused, explicitly linked GMP provider. Private unmanaged handles
-- have explicit release; no claim of automatic production finalization.
#include "axllib"
import from MachineNew;
GmpHostInteger: with {
    fromIntW: IntW -> %;
    +: (%,%) -> %;
    *: (%,%) -> %;
    release!: % -> ();
} == add {
    Rep == Ptr$Machine;
    P ==> Ptr$Machine;
    import { b7GmpFromIntW: IntW -> P;
             b7GmpAdd: (P,P) -> P;
             b7GmpMul: (P,P) -> P;
             b7GmpRelease: P -> (); } from Foreign C;
    fromIntW(x: IntW): % == per b7GmpFromIntW(x);
    (a: %) + (b: %): % == per b7GmpAdd(rep a,rep b);
    (a: %) * (b: %): % == per b7GmpMul(rep a,rep b);
    release!(a: %): () == b7GmpRelease(rep a);
}

providerNative?(): Bool == {import {BoolFalse: () -> Bool;} from Builtin;BoolFalse();}

providerGmp?(): Bool == {import {BoolTrue: () -> Bool;} from Builtin;BoolTrue();}

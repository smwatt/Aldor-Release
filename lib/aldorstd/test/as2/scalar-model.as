-- Capability fixture only: these are not proposed AldorStd scalar APIs.
#include "axllib"
import from SingleInteger;
initialisations: SingleInteger := 0;
initialisationCount(): SingleInteger == initialisations;

define PlusTrait: Category == with { +: (%,%) -> %; }

define ScalarProbe: Category == DataType with {
    PlusTrait;
    zero: () -> %;
    one: () -> %;
    -: (%,%) -> %;
    *: (%,%) -> %;
    =: (%,%) -> Boolean;
    divide: (%,%) -> (%,%);
}

Probe64: ScalarProbe == add {
    Rep == Int64$MachineNew;
    free initialisations;
    initialisations := initialisations + 1;
    import {
        Int64__Zero: () -> Rep; Int64__One: () -> Rep;
        Int64__Add: (Rep,Rep) -> Rep;
        Int64__Sub: (Rep,Rep) -> Rep;
        Int64__Mul: (Rep,Rep) -> Rep;
        Int64__EQ: (Rep,Rep) -> Bits1$MachineNew;
        Int64__Div: (Rep,Rep) -> (Rep,Rep);
    } from Builtin;
    import { test: Bool$MachineNew -> Boolean; } from MachineNew;
    zero(): % == per Int64__Zero();
    one(): % == per Int64__One();
    (x:%)+(y:%): % == per Int64__Add(rep x,rep y);
    (x:%)-(y:%): % == per Int64__Sub(rep x,rep y);
    (x:%)*(y:%): % == per Int64__Mul(rep x,rep y);
    (x:%)=(y:%): Boolean == test(Int64__EQ(rep x,rep y) pretend Bool$MachineNew);
    divide(x:%,y:%): (%,%) == {
        (q,r) := Int64__Div(rep x,rep y); (per q,per r);
    }
}

Probe128: ScalarProbe == add {
    Rep == Int128$MachineNew;
    free initialisations;
    initialisations := initialisations + 1;
    import {
        Int128__Zero: () -> Rep; Int128__One: () -> Rep;
        Int128__Add: (Rep,Rep) -> Rep;
        Int128__Sub: (Rep,Rep) -> Rep;
        Int128__Mul: (Rep,Rep) -> Rep;
        Int128__EQ: (Rep,Rep) -> Bits1$MachineNew;
        Int128__Div: (Rep,Rep) -> (Rep,Rep);
    } from Builtin;
    import { test: Bool$MachineNew -> Boolean; } from MachineNew;
    zero(): % == per Int128__Zero();
    one(): % == per Int128__One();
    (x:%)+(y:%): % == per Int128__Add(rep x,rep y);
    (x:%)-(y:%): % == per Int128__Sub(rep x,rep y);
    (x:%)*(y:%): % == per Int128__Mul(rep x,rep y);
    (x:%)=(y:%): Boolean == test(Int128__EQ(rep x,rep y) pretend Bool$MachineNew);
    divide(x:%,y:%): (%,%) == {
        (q,r) := Int128__Div(rep x,rep y); (per q,per r);
    }
}

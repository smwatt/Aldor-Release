-- Copyright (C) 2026 Stephen M. Watt.
-- See legal/LICENSE in the Aldor distribution for licensing terms.
#include "axllib"

macro Raw128 == Int128$MachineNew;

define WideArithmetic: Category == with {
        zero: () -> %;
        +: (%, %) -> %;
        =: (%, %) -> Boolean;
}

Int128: DataType with {
        WideArithmetic;
        one: () -> %;
        fromRaw: Raw128 -> %;
        toRaw: % -> Raw128;
        -: (%, %) -> %;
        -: % -> %;
        *: (%, %) -> %;
        <: (%, %) -> Boolean;
        <=: (%, %) -> Boolean;
        quotient: (%, %) -> %;
        remainder: (%, %) -> %;
        divide: (%, %) -> (%, %);
} == add {
        Rep == Raw128;
        import {
                Int128__Zero: () -> Rep;
                Int128__One: () -> Rep;
                Int128__Add: (Rep, Rep) -> Rep;
                Int128__Sub: (Rep, Rep) -> Rep;
                Int128__Mul: (Rep, Rep) -> Rep;
                Int128__Neg: Rep -> Rep;
                Int128__EQ: (Rep, Rep) -> Bits1$MachineNew;
                Int128__LT: (Rep, Rep) -> Bits1$MachineNew;
                Int128__LE: (Rep, Rep) -> Bits1$MachineNew;
                Int128__Quo: (Rep, Rep) -> Rep;
                Int128__Rem: (Rep, Rep) -> Rep;
                Int128__Div: (Rep, Rep) -> (Rep, Rep);
        } from Builtin;
        import { test: Bool$MachineNew -> Boolean; } from MachineNew;

        zero(): % == per Int128__Zero();
        one(): % == per Int128__One();
        fromRaw(x: Raw128): % == per x;
        toRaw(x: %): Raw128 == rep x;
        (x: %) + (y: %): % == per Int128__Add(rep x, rep y);
        (x: %) - (y: %): % == per Int128__Sub(rep x, rep y);
        -(x: %): % == per Int128__Neg(rep x);
        (x: %) * (y: %): % == per Int128__Mul(rep x, rep y);
        (x: %) = (y: %): Boolean ==
                test(Int128__EQ(rep x, rep y) pretend Bool$MachineNew);
        (x: %) < (y: %): Boolean ==
                test(Int128__LT(rep x, rep y) pretend Bool$MachineNew);
        (x: %) <= (y: %): Boolean ==
                test(Int128__LE(rep x, rep y) pretend Bool$MachineNew);
        quotient(x: %, y: %): % == per Int128__Quo(rep x, rep y);
        remainder(x: %, y: %): % == per Int128__Rem(rep x, rep y);
        divide(x: %, y: %): (%, %) == {
                (q, r) := Int128__Div(rep x, rep y);
                (per q, per r);
        }
}

Alternate128: DataType with {
        one: () -> %;
        +: (%, %) -> %;
} == add {
        Rep == Raw128;
        import { Int128__One: () -> Rep; Int128__Add: (Rep, Rep) -> Rep; } from Builtin;
        one(): % == per Int128__One();
        (x: %) + (y: %): % == per Int128__Add(rep x, rep y);
}

-- A category refines the kind, not the layout. Its two implementations have
-- different private Reps, which must remain attached to their domain bindings.
define CarrierIdentity: Category == DataType with { identity: % -> %; }
Named128: CarrierIdentity == add {
        Rep == Raw128;
        identity(x: %): % == x;
}
Named64: CarrierIdentity == add {
        Rep == Int64$MachineNew;
        identity(x: %): % == x;
}
NamedExtended128: CarrierIdentity with { copy: % -> %; } == add {
        Rep == Raw128;
        identity(x: %): % == x;
        copy(x: %): % == x;
}

-- A constant category alias must retain the kind of its value, including
-- through another inferred alias and through separately compiled clients.
AliasIdentity == CarrierIdentity;
AliasIdentityAgain == AliasIdentity;
AliasNamed128: AliasIdentityAgain == add {
        Rep == Raw128;
        identity(x: %): % == x;
}
AliasExported128 == Named128;

define LegacyIdentityDefault: Category == with {
        identity: % -> %;
        default { identity(x: %): % == x; }
}
Override128: DataType with { LegacyIdentityDefault; } == add {
        Rep == Raw128;
        identity(x: %): % == x;
}

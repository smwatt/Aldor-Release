---- new-array.as: library FixedInteger "fixed-integer.ao".
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#library FixedInteger "fixed-integer.ao"
#library IndexDigit "index-digit.ao"
#library AggregateTypes "aggregate-types.ao"
import from FixedInteger, IndexDigit, AggregateTypes;

-- One managed trailing array: a length header and contiguous ordinary-carrier
-- elements. No separate descriptor, resizing or manual disposal.
-- Initialize each element with set! before reading it. Element access requires
-- i < length(a). T must use the ordinary generic word carrier.
NewArray(T: Type): LinearAggregateType(T) with {
    new: Nat -> %;
    length: % -> Nat;
    elt: (%, Index) -> T;
    set!: (%, Index, T) -> T;
} == add {
    Rep == Gar$MachineNew;
    import from Nat, Boolean, SingleInteger;
    inline from Nat, Index;
    import {
        Gar__New: (H: Type, E: Type, n: NatW$MachineNew, h: H) -> Rep;
        Gar__Header: (H: Type, E: Type, a: Rep) -> H;
        Gar__Elt: (H: Type, E: Type, a: Rep, i: NatW$MachineNew) -> E;
        Gar__Set: (H: Type, E: Type, a: Rep, i: NatW$MachineNew, x: E) -> E;
        SizeOfWord: () -> SingleInteger;
    } from Builtin;
    -- This type's allocation limit is invariant across calls. Evaluate its
    -- checked unsigned quotient once during domain initialization, not per new.
    local wordBytes: Nat == SizeOfWord() pretend Nat;
    local maxLength: Nat == ((max$Int)@Int pretend Nat) quo wordBytes - 1;
    new(n: Nat): % == {
        -- Up to three elements fit every supported native-word allocation.
        -- This proven small case lets fixed-size constructors eliminate the
        -- invariant-limit load/check, while retaining the full general bound.
        if n > (3@SingleInteger pretend Nat) and n > maxLength then
            error "NewArray: capacity too large";
        per Gar__New(NatW$MachineNew, Word$MachineNew,
                     n pretend NatW$MachineNew, n pretend NatW$MachineNew);
    }
    length(a: %): Nat ==
        Gar__Header(NatW$MachineNew, Word$MachineNew, rep a) pretend Nat;
    generator(a: %): Generator T == generate {
        import from Index;
        i: Nat := 0;
        n := length a;
        while i < n repeat {
            yield elt(a, coerce(i)$Index);
            i := i + 1;
        }
    }
    elt(a: %, i: Index): T ==
        Gar__Elt(NatW$MachineNew, Word$MachineNew, rep a,
                 (coerce(i)$Index) pretend NatW$MachineNew) pretend T;
    set!(a: %, i: Index, x: T): T ==
        Gar__Set(NatW$MachineNew, Word$MachineNew, rep a,
                 (coerce(i)$Index) pretend NatW$MachineNew,
                 x pretend Word$MachineNew) pretend T;
}

-- Numeric-only construction with the same NewArray layout and bounds. The
-- complete user area is a scalar length followed by scalar native words.
-- Existing generic NewArray(T) construction remains pointer-bearing.
ScalarWordStorage: with {
    new: Nat -> NewArray(Nat);
} == add {
    import from Nat, SingleInteger, NewArray(Nat);
    inline from NewArray(Nat);
    import {
        Gar__New: (H: Type, E: Type, n: NatW$MachineNew, h: H) -> Gar$MachineNew;
        SizeOfWord: () -> SingleInteger;
    } from Builtin;
    -- Match generic NewArray's invariant bound and small-count fast path.
    local wordBytes: Nat == SizeOfWord() pretend Nat;
    local maxLength: Nat == ((max$Int)@Int pretend Nat) quo wordBytes - 1;
    new(n: Nat): NewArray(Nat) == {
        if n > (3@SingleInteger pretend Nat) and n > maxLength then
            error "NewArray: capacity too large";
        -- Same scalar native-word header/tail layout as NewArray(Nat).
        -- The static NatW tail gives TRNew its pointer-free proof directly.
        Gar__New(NatW$MachineNew, NatW$MachineNew,
                 n pretend NatW$MachineNew, n pretend NatW$MachineNew)
            pretend NewArray(Nat);
    }
}

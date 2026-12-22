---- index-digit.as: library FixedInteger "fixed-integer.ao".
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
import from FixedInteger;

-- All maps are ordinary native-word maps. Arithmetic has representability
-- preconditions (see doc/Integer.md); these operations do not check bounds.
Index: with {
    coerce: Nat -> %; coerce: % -> Nat;
    0: %; 1: %;
    next: % -> %; prev: % -> %;
    +: (%, Int) -> %; -: (%, Int) -> %; -: (%, %) -> Int;
    =: (%, %) -> Boolean; ~=: (%, %) -> Boolean;
    <: (%, %) -> Boolean; <=: (%, %) -> Boolean;
    >: (%, %) -> Boolean; >=: (%, %) -> Boolean;
} == add {
    Rep == Nat;
    import from Rep;
    inline from Rep;
    coerce(x: Nat): % == per x;
    coerce(x: %): Nat == rep x;
    0: % == per 0; 1: % == per 1;
    next(x: %): % == per(rep x + 1);
    prev(x: %): % == per(rep x - 1);
    -- Int and Nat have the same native-word carrier. Reinterpreting a
    -- displacement implements unsigned addition modulo the native word;
    -- the caller's representability precondition excludes wrapped answers.
    (x: %) + (d: Int): % == per(rep x + (d pretend Nat));
    (x: %) - (d: Int): % == per(rep x - (d pretend Nat));
    (x: %) - (y: %): Int == (rep x - rep y) pretend Int;
    (x: %) = (y: %): Boolean == rep x = rep y;
    (x: %) ~= (y: %): Boolean == rep x ~= rep y;
    (x: %) < (y: %): Boolean == rep x < rep y;
    (x: %) <= (y: %): Boolean == rep x <= rep y;
    (x: %) > (y: %): Boolean == rep x > rep y;
    (x: %) >= (y: %): Boolean == rep x >= rep y;
}

Digit: with {
    coerce: Nat -> %; coerce: % -> Nat;
    0: %; 1: %;
    =: (%, %) -> Boolean; ~=: (%, %) -> Boolean;
    <: (%, %) -> Boolean; <=: (%, %) -> Boolean;
    >: (%, %) -> Boolean; >=: (%, %) -> Boolean;
} == add {
    Rep == Nat;
    import from Rep;
    inline from Rep;
    coerce(x: Nat): % == per x;
    coerce(x: %): Nat == rep x;
    0: % == per 0; 1: % == per 1;
    (x: %) = (y: %): Boolean == rep x = rep y;
    (x: %) ~= (y: %): Boolean == rep x ~= rep y;
    (x: %) < (y: %): Boolean == rep x < rep y;
    (x: %) <= (y: %): Boolean == rep x <= rep y;
    (x: %) > (y: %): Boolean == rep x > rep y;
    (x: %) >= (y: %): Boolean == rep x >= rep y;
}

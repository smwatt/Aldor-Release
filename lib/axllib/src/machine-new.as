---- machine-new.as: Aldor interface to the modern FOAM machine.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-------------------------------------------------------------------------------
---- machine-new.as: Aldor interface to the modern FOAM machine.
---- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
-------------------------------------------------------------------------------
#assert AssertConfig
#assert LibraryLanguage
#include "axllib"
#library BasicLib "basic.ao"
import from BasicLib;

+++ Modern primitive types. Normal imports and the historical Machine are unchanged.
+++ Import the operation categories below from Builtin for direct primitive calls.
+++ Computational semantics, storage representation and runtime ABI are distinct.
MachineNew: with {
    -- Logical Bool is Word-represented. Bits1 remains a separate exact bitstring.
    Bits1: Type;
    Bits2: Type;
    Bits4: Type;
    Bits8: Type;
    Bits16: Type;
    Bits32: Type;
    Bits64: Type;
    Bits128: Type;
    Int1: Type;
    Int2: Type;
    Int4: Type;
    Int8: Type;
    Int16: Type;
    Int32: Type;
    Int64: Type;
    Int128: Type;
    Nat1: Type;
    Nat2: Type;
    Nat4: Type;
    Nat8: Type;
    Nat16: Type;
    Nat32: Type;
    Nat64: Type;
    Nat128: Type;
    Flo16: Type;
    Flo32: Type;
    Flo64: Type;
    Flo128: Type;
    Char32: Type;
    Word: Type;
    Bool: Type;
    IntW: Type;
    NatW: Type;
    FloW: Type;
    Box: Type;
    Arr: Type;
    Het: Type;
    Gar: Type;
    Pair: Type;
    Rec: Type;
    -- Transparent optimization position; historical None is an alias for Single.
    ChainHint: Type;
    Single: ChainHint;
    None: ChainHint;
    First: ChainHint;
    Middle: ChainHint;
    Last: ChainHint;
    -- Distinct enumeration view with Bits8 representation and stable codes0..4.
    HostEnvironment: Type;
    hostAny: HostEnvironment;
    hostFoamInterpreter: HostEnvironment;
    hostC99: HostEnvironment;
    hostCommonLisp: HostEnvironment;
    hostScheme: HostEnvironment;
    hostEnvironmentCode: HostEnvironment -> Bits8;
    =: (HostEnvironment,HostEnvironment) -> Bool;
    hostEnvironment: () -> HostEnvironment;
    hasNativeIntegers?: () -> Bool;
    hasGmpProvider?: () -> Bool;
    usesBdwGc?: () -> Bool;
    -- Int/Nat arithmetic starts at 16 bits. Narrow views exist for established
    -- storage/conversion signatures; no narrow arithmetic is admitted here.
    -- IntW/NatW and FloW resolve from independent explicit target facts.
    -- Word/Box are not aliases of a fixed Bits type or of each other.
    0: Bits1;
    1: Bits1;
    =: (Bits1, Bits1) -> Bool;
    ~=: (Bits1, Bits1) -> Bool;
    0: Bits2;
    1: Bits2;
    =: (Bits2, Bits2) -> Bool;
    ~=: (Bits2, Bits2) -> Bool;
    0: Bits4;
    1: Bits4;
    =: (Bits4, Bits4) -> Bool;
    ~=: (Bits4, Bits4) -> Bool;
    0: Bits8;
    1: Bits8;
    =: (Bits8, Bits8) -> Bool;
    ~=: (Bits8, Bits8) -> Bool;
    0: Bits16;
    1: Bits16;
    =: (Bits16, Bits16) -> Bool;
    ~=: (Bits16, Bits16) -> Bool;
    0: Bits32;
    1: Bits32;
    =: (Bits32, Bits32) -> Bool;
    ~=: (Bits32, Bits32) -> Bool;
    0: Bits64;
    1: Bits64;
    =: (Bits64, Bits64) -> Bool;
    ~=: (Bits64, Bits64) -> Bool;
    0: Bits128;
    1: Bits128;
    =: (Bits128, Bits128) -> Bool;
    ~=: (Bits128, Bits128) -> Bool;
    0: Int16;
    1: Int16;
    +: (Int16, Int16) -> Int16;
    -: (Int16, Int16) -> Int16;
    *: (Int16, Int16) -> Int16;
    quo: (Int16, Int16) -> Int16;
    rem: (Int16, Int16) -> Int16;
    mod: (Int16, Int16) -> Int16;
    =: (Int16, Int16) -> Bool;
    ~=: (Int16, Int16) -> Bool;
    <: (Int16, Int16) -> Bool;
    <=: (Int16, Int16) -> Bool;
    >: (Int16, Int16) -> Bool;
    >=: (Int16, Int16) -> Bool;
    0: Int32;
    1: Int32;
    +: (Int32, Int32) -> Int32;
    -: (Int32, Int32) -> Int32;
    *: (Int32, Int32) -> Int32;
    quo: (Int32, Int32) -> Int32;
    rem: (Int32, Int32) -> Int32;
    mod: (Int32, Int32) -> Int32;
    =: (Int32, Int32) -> Bool;
    ~=: (Int32, Int32) -> Bool;
    <: (Int32, Int32) -> Bool;
    <=: (Int32, Int32) -> Bool;
    >: (Int32, Int32) -> Bool;
    >=: (Int32, Int32) -> Bool;
    0: Int64;
    1: Int64;
    +: (Int64, Int64) -> Int64;
    -: (Int64, Int64) -> Int64;
    *: (Int64, Int64) -> Int64;
    quo: (Int64, Int64) -> Int64;
    rem: (Int64, Int64) -> Int64;
    mod: (Int64, Int64) -> Int64;
    =: (Int64, Int64) -> Bool;
    ~=: (Int64, Int64) -> Bool;
    <: (Int64, Int64) -> Bool;
    <=: (Int64, Int64) -> Bool;
    >: (Int64, Int64) -> Bool;
    >=: (Int64, Int64) -> Bool;
    0: Int128;
    1: Int128;
    +: (Int128, Int128) -> Int128;
    -: (Int128, Int128) -> Int128;
    *: (Int128, Int128) -> Int128;
    quo: (Int128, Int128) -> Int128;
    rem: (Int128, Int128) -> Int128;
    mod: (Int128, Int128) -> Int128;
    =: (Int128, Int128) -> Bool;
    ~=: (Int128, Int128) -> Bool;
    <: (Int128, Int128) -> Bool;
    <=: (Int128, Int128) -> Bool;
    >: (Int128, Int128) -> Bool;
    >=: (Int128, Int128) -> Bool;
    0: Nat16;
    1: Nat16;
    +: (Nat16, Nat16) -> Nat16;
    -: (Nat16, Nat16) -> Nat16;
    *: (Nat16, Nat16) -> Nat16;
    quo: (Nat16, Nat16) -> Nat16;
    rem: (Nat16, Nat16) -> Nat16;
    mod: (Nat16, Nat16) -> Nat16;
    =: (Nat16, Nat16) -> Bool;
    ~=: (Nat16, Nat16) -> Bool;
    <: (Nat16, Nat16) -> Bool;
    <=: (Nat16, Nat16) -> Bool;
    >: (Nat16, Nat16) -> Bool;
    >=: (Nat16, Nat16) -> Bool;
    0: Nat32;
    1: Nat32;
    +: (Nat32, Nat32) -> Nat32;
    -: (Nat32, Nat32) -> Nat32;
    *: (Nat32, Nat32) -> Nat32;
    quo: (Nat32, Nat32) -> Nat32;
    rem: (Nat32, Nat32) -> Nat32;
    mod: (Nat32, Nat32) -> Nat32;
    =: (Nat32, Nat32) -> Bool;
    ~=: (Nat32, Nat32) -> Bool;
    <: (Nat32, Nat32) -> Bool;
    <=: (Nat32, Nat32) -> Bool;
    >: (Nat32, Nat32) -> Bool;
    >=: (Nat32, Nat32) -> Bool;
    0: Nat64;
    1: Nat64;
    +: (Nat64, Nat64) -> Nat64;
    -: (Nat64, Nat64) -> Nat64;
    *: (Nat64, Nat64) -> Nat64;
    quo: (Nat64, Nat64) -> Nat64;
    rem: (Nat64, Nat64) -> Nat64;
    mod: (Nat64, Nat64) -> Nat64;
    =: (Nat64, Nat64) -> Bool;
    ~=: (Nat64, Nat64) -> Bool;
    <: (Nat64, Nat64) -> Bool;
    <=: (Nat64, Nat64) -> Bool;
    >: (Nat64, Nat64) -> Bool;
    >=: (Nat64, Nat64) -> Bool;
    0: Nat128;
    1: Nat128;
    +: (Nat128, Nat128) -> Nat128;
    -: (Nat128, Nat128) -> Nat128;
    *: (Nat128, Nat128) -> Nat128;
    quo: (Nat128, Nat128) -> Nat128;
    rem: (Nat128, Nat128) -> Nat128;
    mod: (Nat128, Nat128) -> Nat128;
    =: (Nat128, Nat128) -> Bool;
    ~=: (Nat128, Nat128) -> Bool;
    <: (Nat128, Nat128) -> Bool;
    <=: (Nat128, Nat128) -> Bool;
    >: (Nat128, Nat128) -> Bool;
    >=: (Nat128, Nat128) -> Bool;
    -- Exact small constants derived from admitted numeric conversions.
    0: Flo32;
    1: Flo32;
    0: Flo64;
    1: Flo64;
    0: FloW;
    1: FloW;
    0: Flo16;
    1: Flo16;
    +: (Flo16, Flo16) -> Flo16;
    -: (Flo16, Flo16) -> Flo16;
    *: (Flo16, Flo16) -> Flo16;
    =: (Flo16, Flo16) -> Bool;
    ~=: (Flo16, Flo16) -> Bool;
    <: (Flo16, Flo16) -> Bool;
    <=: (Flo16, Flo16) -> Bool;
    >: (Flo16, Flo16) -> Bool;
    >=: (Flo16, Flo16) -> Bool;
    +: (Flo32, Flo32) -> Flo32;
    -: (Flo32, Flo32) -> Flo32;
    *: (Flo32, Flo32) -> Flo32;
    =: (Flo32, Flo32) -> Bool;
    ~=: (Flo32, Flo32) -> Bool;
    <: (Flo32, Flo32) -> Bool;
    <=: (Flo32, Flo32) -> Bool;
    >: (Flo32, Flo32) -> Bool;
    >=: (Flo32, Flo32) -> Bool;
    +: (Flo64, Flo64) -> Flo64;
    -: (Flo64, Flo64) -> Flo64;
    *: (Flo64, Flo64) -> Flo64;
    =: (Flo64, Flo64) -> Bool;
    ~=: (Flo64, Flo64) -> Bool;
    <: (Flo64, Flo64) -> Bool;
    <=: (Flo64, Flo64) -> Bool;
    >: (Flo64, Flo64) -> Bool;
    >=: (Flo64, Flo64) -> Bool;
    0: Flo128;
    1: Flo128;
    +: (Flo128, Flo128) -> Flo128;
    -: (Flo128, Flo128) -> Flo128;
    *: (Flo128, Flo128) -> Flo128;
    =: (Flo128, Flo128) -> Bool;
    ~=: (Flo128, Flo128) -> Bool;
    <: (Flo128, Flo128) -> Bool;
    <=: (Flo128, Flo128) -> Bool;
    >: (Flo128, Flo128) -> Bool;
    >=: (Flo128, Flo128) -> Bool;
    =: (Char32, Char32) -> Bool;
    ~=: (Char32, Char32) -> Bool;
    <: (Char32, Char32) -> Bool;
    <=: (Char32, Char32) -> Bool;
    0: IntW;
    1: IntW;
    +: (IntW, IntW) -> IntW;
    -: (IntW, IntW) -> IntW;
    *: (IntW, IntW) -> IntW;
    quo: (IntW, IntW) -> IntW;
    rem: (IntW, IntW) -> IntW;
    mod: (IntW, IntW) -> IntW;
    =: (IntW, IntW) -> Bool;
    ~=: (IntW, IntW) -> Bool;
    <: (IntW, IntW) -> Bool;
    <=: (IntW, IntW) -> Bool;
    >: (IntW, IntW) -> Bool;
    >=: (IntW, IntW) -> Bool;
    0: NatW;
    1: NatW;
    +: (NatW, NatW) -> NatW;
    -: (NatW, NatW) -> NatW;
    *: (NatW, NatW) -> NatW;
    quo: (NatW, NatW) -> NatW;
    rem: (NatW, NatW) -> NatW;
    mod: (NatW, NatW) -> NatW;
    =: (NatW, NatW) -> Bool;
    ~=: (NatW, NatW) -> Bool;
    <: (NatW, NatW) -> Bool;
    <=: (NatW, NatW) -> Bool;
    >: (NatW, NatW) -> Bool;
    >=: (NatW, NatW) -> Bool;
    +: (FloW, FloW) -> FloW;
    -: (FloW, FloW) -> FloW;
    *: (FloW, FloW) -> FloW;
    =: (FloW, FloW) -> Bool;
    ~=: (FloW, FloW) -> Bool;
    <: (FloW, FloW) -> Bool;
    <=: (FloW, FloW) -> Bool;
    >: (FloW, FloW) -> Bool;
    >=: (FloW, FloW) -> Bool;
    =: (Bool,Bool) -> Bool;
    ~=: (Bool,Bool) -> Bool;
    test: Bool -> Boolean;
    false: Bool;
    true: Bool;
    ~: Bool -> Bool;
    /\: (Bool, Bool) -> Bool;
    \/: (Bool, Bool) -> Bool;
    toWord: NatW -> Word;
    fromWord: Word -> NatW;
    bool: Bits1 -> Bool;
    bits: Bool -> Bits1;
} == add {
    Bits1: Type == add;
    Bits2: Type == add;
    Bits4: Type == add;
    Bits8: Type == add;
    Bits16: Type == add;
    Bits32: Type == add;
    Bits64: Type == add;
    Bits128: Type == add;
    Int1: Type == add;
    Int2: Type == add;
    Int4: Type == add;
    Int8: Type == add;
    Int16: Type == add;
    Int32: Type == add;
    Int64: Type == add;
    Int128: Type == add;
    Nat1: Type == add;
    Nat2: Type == add;
    Nat4: Type == add;
    Nat8: Type == add;
    Nat16: Type == add;
    Nat32: Type == add;
    Nat64: Type == add;
    Nat128: Type == add;
    Flo16: Type == add;
    Flo32: Type == add;
    Flo64: Type == add;
    Flo128: Type == add;
    Char32: Type == add;
    Word: Type == add;
    Bool: Type == add;
    IntW: Type == add;
    NatW: Type == add;
    FloW: Type == add;
    Box: Type == add;
    Arr: Type == add;
    Het: Type == add;
    Gar: Type == add;
    Pair: Type == add;
    Rec: Type == add;
    ChainHint: Type == add;
    None: ChainHint == {import {Bits2__Zero:()->Bits2;} from Builtin;Bits2__Zero() pretend ChainHint;}
    Single: ChainHint == None;
    First: ChainHint == {import {Bits1__Ones:()->Bits1;Convert2__ZeroExtend1:Bits1->Bits2;} from Builtin;Convert2__ZeroExtend1(Bits1__Ones()) pretend ChainHint;}
    Middle: ChainHint == {import {Bits2__ShL:(Bits2,Nat64)->Bits2;Nat64__One:()->Nat64;} from Builtin;Bits2__ShL(First pretend Bits2,Nat64__One()) pretend ChainHint;}
    Last: ChainHint == {import {Bits2__Or:(Bits2,Bits2)->Bits2;} from Builtin;Bits2__Or(First pretend Bits2,Middle pretend Bits2) pretend ChainHint;}
    HostEnvironment: Type == add;
    -- Only these bounded values and the primitive query construct the enum.
    -- These explicit representation casts preserve the valid enum codes0..4.
    hostAny: HostEnvironment == {import {Bits8__Zero:()->Bits8;} from Builtin;Bits8__Zero() pretend HostEnvironment;}
    hostFoamInterpreter: HostEnvironment == {import {Bits1__Ones:()->Bits1;Convert8__ZeroExtend1:Bits1->Bits8;} from Builtin;Convert8__ZeroExtend1(Bits1__Ones()) pretend HostEnvironment;}
    hostC99: HostEnvironment == {
        import {Bits8__ShL:(Bits8,Nat64)->Bits8;Nat64__One:()->Nat64;} from Builtin;
        Bits8__ShL(hostEnvironmentCode(hostFoamInterpreter),Nat64__One()) pretend HostEnvironment;
    }
    hostCommonLisp: HostEnvironment == {import {Bits8__Or:(Bits8,Bits8)->Bits8;} from Builtin;Bits8__Or(hostEnvironmentCode(hostC99),hostEnvironmentCode(hostFoamInterpreter)) pretend HostEnvironment;}
    hostScheme: HostEnvironment == {
        import {Bits8__ShL:(Bits8,Nat64)->Bits8;Nat64__One:()->Nat64;} from Builtin;
        Bits8__ShL(hostEnvironmentCode(hostC99),Nat64__One()) pretend HostEnvironment;
    }
    hostEnvironmentCode(x: HostEnvironment): Bits8 == x pretend Bits8;
    (a: HostEnvironment) = (b: HostEnvironment): Bool == {import {Bits8__EQ:(Bits8,Bits8)->Bits1;} from Builtin;Bits8__EQ(hostEnvironmentCode a,hostEnvironmentCode b) pretend Bool;}
    hostEnvironment(): HostEnvironment == {import {Host__Environment:()->Bits8;} from Builtin;Host__Environment() pretend HostEnvironment;}
    hasNativeIntegers?(): Bool == {import {Host__HasNativeIntegers: () -> Bool;} from Builtin;Host__HasNativeIntegers();}
    hasGmpProvider?(): Bool == {import {Host__HasGmpProvider: () -> Bool;} from Builtin;Host__HasGmpProvider();}
    usesBdwGc?(): Bool == {import {Host__UsesBdwGc: () -> Bool;} from Builtin;Host__UsesBdwGc();}
    0: Bits1 == { import { Bits1__Zero: () -> Bits1; } from Builtin; Bits1__Zero() };
    1: Bits1 == { import { Bits1__Ones: () -> Bits1; } from Builtin; Bits1__Ones() };
    (a: Bits1) = (b: Bits1): Bool == { import { Bits1__EQ: (Bits1,Bits1) -> Bits1; } from Builtin; Bits1__EQ(a,b) pretend Bool };
    (a: Bits1) ~= (b: Bits1): Bool == { import { Bits1__NE: (Bits1,Bits1) -> Bits1; } from Builtin; Bits1__NE(a,b) pretend Bool };
    0: Bits2 == { import { Bits2__Zero: () -> Bits2; } from Builtin; Bits2__Zero() };
    1: Bits2 == { import { Bits1__Ones: () -> Bits1; Convert2__ZeroExtend1: Bits1 -> Bits2; } from Builtin; Convert2__ZeroExtend1(Bits1__Ones()) };
    (a: Bits2) = (b: Bits2): Bool == { import { Bits2__EQ: (Bits2,Bits2) -> Bits1; } from Builtin; Bits2__EQ(a,b) pretend Bool };
    (a: Bits2) ~= (b: Bits2): Bool == { import { Bits2__NE: (Bits2,Bits2) -> Bits1; } from Builtin; Bits2__NE(a,b) pretend Bool };
    0: Bits4 == { import { Bits4__Zero: () -> Bits4; } from Builtin; Bits4__Zero() };
    1: Bits4 == { import { Bits1__Ones: () -> Bits1; Convert4__ZeroExtend1: Bits1 -> Bits4; } from Builtin; Convert4__ZeroExtend1(Bits1__Ones()) };
    (a: Bits4) = (b: Bits4): Bool == { import { Bits4__EQ: (Bits4,Bits4) -> Bits1; } from Builtin; Bits4__EQ(a,b) pretend Bool };
    (a: Bits4) ~= (b: Bits4): Bool == { import { Bits4__NE: (Bits4,Bits4) -> Bits1; } from Builtin; Bits4__NE(a,b) pretend Bool };
    0: Bits8 == { import { Bits8__Zero: () -> Bits8; } from Builtin; Bits8__Zero() };
    1: Bits8 == { import { Bits1__Ones: () -> Bits1; Convert8__ZeroExtend1: Bits1 -> Bits8; } from Builtin; Convert8__ZeroExtend1(Bits1__Ones()) };
    (a: Bits8) = (b: Bits8): Bool == { import { Bits8__EQ: (Bits8,Bits8) -> Bits1; } from Builtin; Bits8__EQ(a,b) pretend Bool };
    (a: Bits8) ~= (b: Bits8): Bool == { import { Bits8__NE: (Bits8,Bits8) -> Bits1; } from Builtin; Bits8__NE(a,b) pretend Bool };
    0: Bits16 == { import { Bits16__Zero: () -> Bits16; } from Builtin; Bits16__Zero() };
    1: Bits16 == { import { Bits1__Ones: () -> Bits1; Convert16__ZeroExtend1: Bits1 -> Bits16; } from Builtin; Convert16__ZeroExtend1(Bits1__Ones()) };
    (a: Bits16) = (b: Bits16): Bool == { import { Bits16__EQ: (Bits16,Bits16) -> Bits1; } from Builtin; Bits16__EQ(a,b) pretend Bool };
    (a: Bits16) ~= (b: Bits16): Bool == { import { Bits16__NE: (Bits16,Bits16) -> Bits1; } from Builtin; Bits16__NE(a,b) pretend Bool };
    0: Bits32 == { import { Bits32__Zero: () -> Bits32; } from Builtin; Bits32__Zero() };
    1: Bits32 == { import { Bits1__Ones: () -> Bits1; Convert32__ZeroExtend1: Bits1 -> Bits32; } from Builtin; Convert32__ZeroExtend1(Bits1__Ones()) };
    (a: Bits32) = (b: Bits32): Bool == { import { Bits32__EQ: (Bits32,Bits32) -> Bits1; } from Builtin; Bits32__EQ(a,b) pretend Bool };
    (a: Bits32) ~= (b: Bits32): Bool == { import { Bits32__NE: (Bits32,Bits32) -> Bits1; } from Builtin; Bits32__NE(a,b) pretend Bool };
    0: Bits64 == { import { Bits64__Zero: () -> Bits64; } from Builtin; Bits64__Zero() };
    1: Bits64 == { import { Bits1__Ones: () -> Bits1; Convert64__ZeroExtend1: Bits1 -> Bits64; } from Builtin; Convert64__ZeroExtend1(Bits1__Ones()) };
    (a: Bits64) = (b: Bits64): Bool == { import { Bits64__EQ: (Bits64,Bits64) -> Bits1; } from Builtin; Bits64__EQ(a,b) pretend Bool };
    (a: Bits64) ~= (b: Bits64): Bool == { import { Bits64__NE: (Bits64,Bits64) -> Bits1; } from Builtin; Bits64__NE(a,b) pretend Bool };
    0: Bits128 == { import { Bits128__Zero: () -> Bits128; } from Builtin; Bits128__Zero() };
    1: Bits128 == { import { Bits1__Ones: () -> Bits1; Convert128__ZeroExtend1: Bits1 -> Bits128; } from Builtin; Convert128__ZeroExtend1(Bits1__Ones()) };
    (a: Bits128) = (b: Bits128): Bool == { import { Bits128__EQ: (Bits128,Bits128) -> Bits1; } from Builtin; Bits128__EQ(a,b) pretend Bool };
    (a: Bits128) ~= (b: Bits128): Bool == { import { Bits128__NE: (Bits128,Bits128) -> Bits1; } from Builtin; Bits128__NE(a,b) pretend Bool };
    0: Int16 == { import { Int16__Zero: () -> Int16; } from Builtin; Int16__Zero() };
    1: Int16 == { import { Int16__One: () -> Int16; } from Builtin; Int16__One() };
    (a: Int16) + (b: Int16): Int16 == { import { Int16__Add: (Int16,Int16) -> Int16; } from Builtin; Int16__Add(a,b) };
    (a: Int16) - (b: Int16): Int16 == { import { Int16__Sub: (Int16,Int16) -> Int16; } from Builtin; Int16__Sub(a,b) };
    (a: Int16) * (b: Int16): Int16 == { import { Int16__Mul: (Int16,Int16) -> Int16; } from Builtin; Int16__Mul(a,b) };
    (a: Int16) quo (b: Int16): Int16 == { import { Int16__Quo: (Int16,Int16) -> Int16; } from Builtin; Int16__Quo(a,b) };
    (a: Int16) rem (b: Int16): Int16 == { import { Int16__Rem: (Int16,Int16) -> Int16; } from Builtin; Int16__Rem(a,b) };
    (a: Int16) mod (b: Int16): Int16 == { import { Int16__Mod: (Int16,Int16) -> Int16; } from Builtin; Int16__Mod(a,b) };
    (a: Int16) = (b: Int16): Bool == { import { Int16__EQ: (Int16,Int16) -> Bits1; } from Builtin; Int16__EQ(a,b) pretend Bool };
    (a: Int16) ~= (b: Int16): Bool == { import { Int16__NE: (Int16,Int16) -> Bits1; } from Builtin; Int16__NE(a,b) pretend Bool };
    (a: Int16) < (b: Int16): Bool == { import { Int16__LT: (Int16,Int16) -> Bits1; } from Builtin; Int16__LT(a,b) pretend Bool };
    (a: Int16) <= (b: Int16): Bool == { import { Int16__LE: (Int16,Int16) -> Bits1; } from Builtin; Int16__LE(a,b) pretend Bool };
    (a: Int16) > (b: Int16): Bool == { import { Int16__GT: (Int16,Int16) -> Bits1; } from Builtin; Int16__GT(a,b) pretend Bool };
    (a: Int16) >= (b: Int16): Bool == { import { Int16__GE: (Int16,Int16) -> Bits1; } from Builtin; Int16__GE(a,b) pretend Bool };
    0: Int32 == { import { Int32__Zero: () -> Int32; } from Builtin; Int32__Zero() };
    1: Int32 == { import { Int32__One: () -> Int32; } from Builtin; Int32__One() };
    (a: Int32) + (b: Int32): Int32 == { import { Int32__Add: (Int32,Int32) -> Int32; } from Builtin; Int32__Add(a,b) };
    (a: Int32) - (b: Int32): Int32 == { import { Int32__Sub: (Int32,Int32) -> Int32; } from Builtin; Int32__Sub(a,b) };
    (a: Int32) * (b: Int32): Int32 == { import { Int32__Mul: (Int32,Int32) -> Int32; } from Builtin; Int32__Mul(a,b) };
    (a: Int32) quo (b: Int32): Int32 == { import { Int32__Quo: (Int32,Int32) -> Int32; } from Builtin; Int32__Quo(a,b) };
    (a: Int32) rem (b: Int32): Int32 == { import { Int32__Rem: (Int32,Int32) -> Int32; } from Builtin; Int32__Rem(a,b) };
    (a: Int32) mod (b: Int32): Int32 == { import { Int32__Mod: (Int32,Int32) -> Int32; } from Builtin; Int32__Mod(a,b) };
    (a: Int32) = (b: Int32): Bool == { import { Int32__EQ: (Int32,Int32) -> Bits1; } from Builtin; Int32__EQ(a,b) pretend Bool };
    (a: Int32) ~= (b: Int32): Bool == { import { Int32__NE: (Int32,Int32) -> Bits1; } from Builtin; Int32__NE(a,b) pretend Bool };
    (a: Int32) < (b: Int32): Bool == { import { Int32__LT: (Int32,Int32) -> Bits1; } from Builtin; Int32__LT(a,b) pretend Bool };
    (a: Int32) <= (b: Int32): Bool == { import { Int32__LE: (Int32,Int32) -> Bits1; } from Builtin; Int32__LE(a,b) pretend Bool };
    (a: Int32) > (b: Int32): Bool == { import { Int32__GT: (Int32,Int32) -> Bits1; } from Builtin; Int32__GT(a,b) pretend Bool };
    (a: Int32) >= (b: Int32): Bool == { import { Int32__GE: (Int32,Int32) -> Bits1; } from Builtin; Int32__GE(a,b) pretend Bool };
    0: Int64 == { import { Int64__Zero: () -> Int64; } from Builtin; Int64__Zero() };
    1: Int64 == { import { Int64__One: () -> Int64; } from Builtin; Int64__One() };
    (a: Int64) + (b: Int64): Int64 == { import { Int64__Add: (Int64,Int64) -> Int64; } from Builtin; Int64__Add(a,b) };
    (a: Int64) - (b: Int64): Int64 == { import { Int64__Sub: (Int64,Int64) -> Int64; } from Builtin; Int64__Sub(a,b) };
    (a: Int64) * (b: Int64): Int64 == { import { Int64__Mul: (Int64,Int64) -> Int64; } from Builtin; Int64__Mul(a,b) };
    (a: Int64) quo (b: Int64): Int64 == { import { Int64__Quo: (Int64,Int64) -> Int64; } from Builtin; Int64__Quo(a,b) };
    (a: Int64) rem (b: Int64): Int64 == { import { Int64__Rem: (Int64,Int64) -> Int64; } from Builtin; Int64__Rem(a,b) };
    (a: Int64) mod (b: Int64): Int64 == { import { Int64__Mod: (Int64,Int64) -> Int64; } from Builtin; Int64__Mod(a,b) };
    (a: Int64) = (b: Int64): Bool == { import { Int64__EQ: (Int64,Int64) -> Bits1; } from Builtin; Int64__EQ(a,b) pretend Bool };
    (a: Int64) ~= (b: Int64): Bool == { import { Int64__NE: (Int64,Int64) -> Bits1; } from Builtin; Int64__NE(a,b) pretend Bool };
    (a: Int64) < (b: Int64): Bool == { import { Int64__LT: (Int64,Int64) -> Bits1; } from Builtin; Int64__LT(a,b) pretend Bool };
    (a: Int64) <= (b: Int64): Bool == { import { Int64__LE: (Int64,Int64) -> Bits1; } from Builtin; Int64__LE(a,b) pretend Bool };
    (a: Int64) > (b: Int64): Bool == { import { Int64__GT: (Int64,Int64) -> Bits1; } from Builtin; Int64__GT(a,b) pretend Bool };
    (a: Int64) >= (b: Int64): Bool == { import { Int64__GE: (Int64,Int64) -> Bits1; } from Builtin; Int64__GE(a,b) pretend Bool };
    0: Int128 == { import { Int128__Zero: () -> Int128; } from Builtin; Int128__Zero() };
    1: Int128 == { import { Int128__One: () -> Int128; } from Builtin; Int128__One() };
    (a: Int128) + (b: Int128): Int128 == { import { Int128__Add: (Int128,Int128) -> Int128; } from Builtin; Int128__Add(a,b) };
    (a: Int128) - (b: Int128): Int128 == { import { Int128__Sub: (Int128,Int128) -> Int128; } from Builtin; Int128__Sub(a,b) };
    (a: Int128) * (b: Int128): Int128 == { import { Int128__Mul: (Int128,Int128) -> Int128; } from Builtin; Int128__Mul(a,b) };
    (a: Int128) quo (b: Int128): Int128 == { import { Int128__Quo: (Int128,Int128) -> Int128; } from Builtin; Int128__Quo(a,b) };
    (a: Int128) rem (b: Int128): Int128 == { import { Int128__Rem: (Int128,Int128) -> Int128; } from Builtin; Int128__Rem(a,b) };
    (a: Int128) mod (b: Int128): Int128 == { import { Int128__Mod: (Int128,Int128) -> Int128; } from Builtin; Int128__Mod(a,b) };
    (a: Int128) = (b: Int128): Bool == { import { Int128__EQ: (Int128,Int128) -> Bits1; } from Builtin; Int128__EQ(a,b) pretend Bool };
    (a: Int128) ~= (b: Int128): Bool == { import { Int128__NE: (Int128,Int128) -> Bits1; } from Builtin; Int128__NE(a,b) pretend Bool };
    (a: Int128) < (b: Int128): Bool == { import { Int128__LT: (Int128,Int128) -> Bits1; } from Builtin; Int128__LT(a,b) pretend Bool };
    (a: Int128) <= (b: Int128): Bool == { import { Int128__LE: (Int128,Int128) -> Bits1; } from Builtin; Int128__LE(a,b) pretend Bool };
    (a: Int128) > (b: Int128): Bool == { import { Int128__GT: (Int128,Int128) -> Bits1; } from Builtin; Int128__GT(a,b) pretend Bool };
    (a: Int128) >= (b: Int128): Bool == { import { Int128__GE: (Int128,Int128) -> Bits1; } from Builtin; Int128__GE(a,b) pretend Bool };
    0: Nat16 == { import { Nat16__Zero: () -> Nat16; } from Builtin; Nat16__Zero() };
    1: Nat16 == { import { Nat16__One: () -> Nat16; } from Builtin; Nat16__One() };
    (a: Nat16) + (b: Nat16): Nat16 == { import { Nat16__Add: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Add(a,b) };
    (a: Nat16) - (b: Nat16): Nat16 == { import { Nat16__Sub: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Sub(a,b) };
    (a: Nat16) * (b: Nat16): Nat16 == { import { Nat16__Mul: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Mul(a,b) };
    (a: Nat16) quo (b: Nat16): Nat16 == { import { Nat16__Quo: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Quo(a,b) };
    (a: Nat16) rem (b: Nat16): Nat16 == { import { Nat16__Rem: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Rem(a,b) };
    (a: Nat16) mod (b: Nat16): Nat16 == { import { Nat16__Mod: (Nat16,Nat16) -> Nat16; } from Builtin; Nat16__Mod(a,b) };
    (a: Nat16) = (b: Nat16): Bool == { import { Nat16__EQ: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__EQ(a,b) pretend Bool };
    (a: Nat16) ~= (b: Nat16): Bool == { import { Nat16__NE: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__NE(a,b) pretend Bool };
    (a: Nat16) < (b: Nat16): Bool == { import { Nat16__LT: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__LT(a,b) pretend Bool };
    (a: Nat16) <= (b: Nat16): Bool == { import { Nat16__LE: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__LE(a,b) pretend Bool };
    (a: Nat16) > (b: Nat16): Bool == { import { Nat16__GT: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__GT(a,b) pretend Bool };
    (a: Nat16) >= (b: Nat16): Bool == { import { Nat16__GE: (Nat16,Nat16) -> Bits1; } from Builtin; Nat16__GE(a,b) pretend Bool };
    0: Nat32 == { import { Nat32__Zero: () -> Nat32; } from Builtin; Nat32__Zero() };
    1: Nat32 == { import { Nat32__One: () -> Nat32; } from Builtin; Nat32__One() };
    (a: Nat32) + (b: Nat32): Nat32 == { import { Nat32__Add: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Add(a,b) };
    (a: Nat32) - (b: Nat32): Nat32 == { import { Nat32__Sub: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Sub(a,b) };
    (a: Nat32) * (b: Nat32): Nat32 == { import { Nat32__Mul: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Mul(a,b) };
    (a: Nat32) quo (b: Nat32): Nat32 == { import { Nat32__Quo: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Quo(a,b) };
    (a: Nat32) rem (b: Nat32): Nat32 == { import { Nat32__Rem: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Rem(a,b) };
    (a: Nat32) mod (b: Nat32): Nat32 == { import { Nat32__Mod: (Nat32,Nat32) -> Nat32; } from Builtin; Nat32__Mod(a,b) };
    (a: Nat32) = (b: Nat32): Bool == { import { Nat32__EQ: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__EQ(a,b) pretend Bool };
    (a: Nat32) ~= (b: Nat32): Bool == { import { Nat32__NE: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__NE(a,b) pretend Bool };
    (a: Nat32) < (b: Nat32): Bool == { import { Nat32__LT: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__LT(a,b) pretend Bool };
    (a: Nat32) <= (b: Nat32): Bool == { import { Nat32__LE: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__LE(a,b) pretend Bool };
    (a: Nat32) > (b: Nat32): Bool == { import { Nat32__GT: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__GT(a,b) pretend Bool };
    (a: Nat32) >= (b: Nat32): Bool == { import { Nat32__GE: (Nat32,Nat32) -> Bits1; } from Builtin; Nat32__GE(a,b) pretend Bool };
    0: Nat64 == { import { Nat64__Zero: () -> Nat64; } from Builtin; Nat64__Zero() };
    1: Nat64 == { import { Nat64__One: () -> Nat64; } from Builtin; Nat64__One() };
    (a: Nat64) + (b: Nat64): Nat64 == { import { Nat64__Add: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Add(a,b) };
    (a: Nat64) - (b: Nat64): Nat64 == { import { Nat64__Sub: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Sub(a,b) };
    (a: Nat64) * (b: Nat64): Nat64 == { import { Nat64__Mul: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Mul(a,b) };
    (a: Nat64) quo (b: Nat64): Nat64 == { import { Nat64__Quo: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Quo(a,b) };
    (a: Nat64) rem (b: Nat64): Nat64 == { import { Nat64__Rem: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Rem(a,b) };
    (a: Nat64) mod (b: Nat64): Nat64 == { import { Nat64__Mod: (Nat64,Nat64) -> Nat64; } from Builtin; Nat64__Mod(a,b) };
    (a: Nat64) = (b: Nat64): Bool == { import { Nat64__EQ: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__EQ(a,b) pretend Bool };
    (a: Nat64) ~= (b: Nat64): Bool == { import { Nat64__NE: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__NE(a,b) pretend Bool };
    (a: Nat64) < (b: Nat64): Bool == { import { Nat64__LT: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__LT(a,b) pretend Bool };
    (a: Nat64) <= (b: Nat64): Bool == { import { Nat64__LE: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__LE(a,b) pretend Bool };
    (a: Nat64) > (b: Nat64): Bool == { import { Nat64__GT: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__GT(a,b) pretend Bool };
    (a: Nat64) >= (b: Nat64): Bool == { import { Nat64__GE: (Nat64,Nat64) -> Bits1; } from Builtin; Nat64__GE(a,b) pretend Bool };
    0: Nat128 == { import { Nat128__Zero: () -> Nat128; } from Builtin; Nat128__Zero() };
    1: Nat128 == { import { Nat128__One: () -> Nat128; } from Builtin; Nat128__One() };
    (a: Nat128) + (b: Nat128): Nat128 == { import { Nat128__Add: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Add(a,b) };
    (a: Nat128) - (b: Nat128): Nat128 == { import { Nat128__Sub: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Sub(a,b) };
    (a: Nat128) * (b: Nat128): Nat128 == { import { Nat128__Mul: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Mul(a,b) };
    (a: Nat128) quo (b: Nat128): Nat128 == { import { Nat128__Quo: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Quo(a,b) };
    (a: Nat128) rem (b: Nat128): Nat128 == { import { Nat128__Rem: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Rem(a,b) };
    (a: Nat128) mod (b: Nat128): Nat128 == { import { Nat128__Mod: (Nat128,Nat128) -> Nat128; } from Builtin; Nat128__Mod(a,b) };
    (a: Nat128) = (b: Nat128): Bool == { import { Nat128__EQ: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__EQ(a,b) pretend Bool };
    (a: Nat128) ~= (b: Nat128): Bool == { import { Nat128__NE: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__NE(a,b) pretend Bool };
    (a: Nat128) < (b: Nat128): Bool == { import { Nat128__LT: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__LT(a,b) pretend Bool };
    (a: Nat128) <= (b: Nat128): Bool == { import { Nat128__LE: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__LE(a,b) pretend Bool };
    (a: Nat128) > (b: Nat128): Bool == { import { Nat128__GT: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__GT(a,b) pretend Bool };
    (a: Nat128) >= (b: Nat128): Bool == { import { Nat128__GE: (Nat128,Nat128) -> Bits1; } from Builtin; Nat128__GE(a,b) pretend Bool };
    0: Flo32 == { import { Int32__Zero: () -> Int32; Int32ToFlo32: Int32 -> Flo32; } from Builtin; Int32ToFlo32(Int32__Zero()) };
    1: Flo32 == { import { Int32__One: () -> Int32; Int32ToFlo32: Int32 -> Flo32; } from Builtin; Int32ToFlo32(Int32__One()) };
    0: Flo64 == { import { Int32__Zero: () -> Int32; Int32ToFlo64: Int32 -> Flo64; } from Builtin; Int32ToFlo64(Int32__Zero()) };
    1: Flo64 == { import { Int32__One: () -> Int32; Int32ToFlo64: Int32 -> Flo64; } from Builtin; Int32ToFlo64(Int32__One()) };
    0: FloW == { import { Int32__Zero: () -> Int32; Int32ToFloW: Int32 -> FloW; } from Builtin; Int32ToFloW(Int32__Zero()) };
    1: FloW == { import { Int32__One: () -> Int32; Int32ToFloW: Int32 -> FloW; } from Builtin; Int32ToFloW(Int32__One()) };
    0: Flo16 == { import { Flo16__Zero: () -> Flo16; } from Builtin; Flo16__Zero() };
    1: Flo16 == { import { Flo16__One: () -> Flo16; } from Builtin; Flo16__One() };
    (a: Flo16) + (b: Flo16): Flo16 == { import { Flo16__Add: (Flo16,Flo16) -> Flo16; } from Builtin; Flo16__Add(a,b) };
    (a: Flo16) - (b: Flo16): Flo16 == { import { Flo16__Sub: (Flo16,Flo16) -> Flo16; } from Builtin; Flo16__Sub(a,b) };
    (a: Flo16) * (b: Flo16): Flo16 == { import { Flo16__Mul: (Flo16,Flo16) -> Flo16; } from Builtin; Flo16__Mul(a,b) };
    (a: Flo16) = (b: Flo16): Bool == { import { Flo16__EQ: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__EQ(a,b) pretend Bool };
    (a: Flo16) ~= (b: Flo16): Bool == { import { Flo16__NE: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__NE(a,b) pretend Bool };
    (a: Flo16) < (b: Flo16): Bool == { import { Flo16__LT: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__LT(a,b) pretend Bool };
    (a: Flo16) <= (b: Flo16): Bool == { import { Flo16__LE: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__LE(a,b) pretend Bool };
    (a: Flo16) > (b: Flo16): Bool == { import { Flo16__GT: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__GT(a,b) pretend Bool };
    (a: Flo16) >= (b: Flo16): Bool == { import { Flo16__GE: (Flo16,Flo16) -> Bits1; } from Builtin; Flo16__GE(a,b) pretend Bool };
    (a: Flo32) + (b: Flo32): Flo32 == { import { Flo32__Add: (Flo32,Flo32) -> Flo32; } from Builtin; Flo32__Add(a,b) };
    (a: Flo32) - (b: Flo32): Flo32 == { import { Flo32__Sub: (Flo32,Flo32) -> Flo32; } from Builtin; Flo32__Sub(a,b) };
    (a: Flo32) * (b: Flo32): Flo32 == { import { Flo32__Mul: (Flo32,Flo32) -> Flo32; } from Builtin; Flo32__Mul(a,b) };
    (a: Flo32) = (b: Flo32): Bool == { import { Flo32__EQ: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__EQ(a,b) pretend Bool };
    (a: Flo32) ~= (b: Flo32): Bool == { import { Flo32__NE: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__NE(a,b) pretend Bool };
    (a: Flo32) < (b: Flo32): Bool == { import { Flo32__LT: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__LT(a,b) pretend Bool };
    (a: Flo32) <= (b: Flo32): Bool == { import { Flo32__LE: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__LE(a,b) pretend Bool };
    (a: Flo32) > (b: Flo32): Bool == { import { Flo32__GT: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__GT(a,b) pretend Bool };
    (a: Flo32) >= (b: Flo32): Bool == { import { Flo32__GE: (Flo32,Flo32) -> Bits1; } from Builtin; Flo32__GE(a,b) pretend Bool };
    (a: Flo64) + (b: Flo64): Flo64 == { import { Flo64__Add: (Flo64,Flo64) -> Flo64; } from Builtin; Flo64__Add(a,b) };
    (a: Flo64) - (b: Flo64): Flo64 == { import { Flo64__Sub: (Flo64,Flo64) -> Flo64; } from Builtin; Flo64__Sub(a,b) };
    (a: Flo64) * (b: Flo64): Flo64 == { import { Flo64__Mul: (Flo64,Flo64) -> Flo64; } from Builtin; Flo64__Mul(a,b) };
    (a: Flo64) = (b: Flo64): Bool == { import { Flo64__EQ: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__EQ(a,b) pretend Bool };
    (a: Flo64) ~= (b: Flo64): Bool == { import { Flo64__NE: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__NE(a,b) pretend Bool };
    (a: Flo64) < (b: Flo64): Bool == { import { Flo64__LT: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__LT(a,b) pretend Bool };
    (a: Flo64) <= (b: Flo64): Bool == { import { Flo64__LE: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__LE(a,b) pretend Bool };
    (a: Flo64) > (b: Flo64): Bool == { import { Flo64__GT: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__GT(a,b) pretend Bool };
    (a: Flo64) >= (b: Flo64): Bool == { import { Flo64__GE: (Flo64,Flo64) -> Bits1; } from Builtin; Flo64__GE(a,b) pretend Bool };
    0: Flo128 == { import { Flo128__Zero: () -> Flo128; } from Builtin; Flo128__Zero() };
    1: Flo128 == { import { Flo128__One: () -> Flo128; } from Builtin; Flo128__One() };
    (a: Flo128) + (b: Flo128): Flo128 == { import { Flo128__Add: (Flo128,Flo128) -> Flo128; } from Builtin; Flo128__Add(a,b) };
    (a: Flo128) - (b: Flo128): Flo128 == { import { Flo128__Sub: (Flo128,Flo128) -> Flo128; } from Builtin; Flo128__Sub(a,b) };
    (a: Flo128) * (b: Flo128): Flo128 == { import { Flo128__Mul: (Flo128,Flo128) -> Flo128; } from Builtin; Flo128__Mul(a,b) };
    (a: Flo128) = (b: Flo128): Bool == { import { Flo128__EQ: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__EQ(a,b) pretend Bool };
    (a: Flo128) ~= (b: Flo128): Bool == { import { Flo128__NE: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__NE(a,b) pretend Bool };
    (a: Flo128) < (b: Flo128): Bool == { import { Flo128__LT: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__LT(a,b) pretend Bool };
    (a: Flo128) <= (b: Flo128): Bool == { import { Flo128__LE: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__LE(a,b) pretend Bool };
    (a: Flo128) > (b: Flo128): Bool == { import { Flo128__GT: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__GT(a,b) pretend Bool };
    (a: Flo128) >= (b: Flo128): Bool == { import { Flo128__GE: (Flo128,Flo128) -> Bits1; } from Builtin; Flo128__GE(a,b) pretend Bool };
    (a: Char32) = (b: Char32): Bool == { import { Char32__EQ: (Char32,Char32) -> Bits1; } from Builtin; Char32__EQ(a,b) pretend Bool };
    (a: Char32) ~= (b: Char32): Bool == { import { Char32__NE: (Char32,Char32) -> Bits1; } from Builtin; Char32__NE(a,b) pretend Bool };
    (a: Char32) < (b: Char32): Bool == { import { Char32__LT: (Char32,Char32) -> Bits1; } from Builtin; Char32__LT(a,b) pretend Bool };
    (a: Char32) <= (b: Char32): Bool == { import { Char32__LE: (Char32,Char32) -> Bits1; } from Builtin; Char32__LE(a,b) pretend Bool };
    0: IntW == { import { IntW__Zero: () -> IntW; } from Builtin; IntW__Zero() };
    1: IntW == { import { IntW__One: () -> IntW; } from Builtin; IntW__One() };
    (a: IntW) + (b: IntW): IntW == { import { IntW__Add: (IntW,IntW) -> IntW; } from Builtin; IntW__Add(a,b) };
    (a: IntW) - (b: IntW): IntW == { import { IntW__Sub: (IntW,IntW) -> IntW; } from Builtin; IntW__Sub(a,b) };
    (a: IntW) * (b: IntW): IntW == { import { IntW__Mul: (IntW,IntW) -> IntW; } from Builtin; IntW__Mul(a,b) };
    (a: IntW) quo (b: IntW): IntW == { import { IntW__Quo: (IntW,IntW) -> IntW; } from Builtin; IntW__Quo(a,b) };
    (a: IntW) rem (b: IntW): IntW == { import { IntW__Rem: (IntW,IntW) -> IntW; } from Builtin; IntW__Rem(a,b) };
    (a: IntW) mod (b: IntW): IntW == { import { IntW__Mod: (IntW,IntW) -> IntW; } from Builtin; IntW__Mod(a,b) };
    (a: IntW) = (b: IntW): Bool == { import { IntW__EQ: (IntW,IntW) -> Bits1; } from Builtin; IntW__EQ(a,b) pretend Bool };
    (a: IntW) ~= (b: IntW): Bool == { import { IntW__NE: (IntW,IntW) -> Bits1; } from Builtin; IntW__NE(a,b) pretend Bool };
    (a: IntW) < (b: IntW): Bool == { import { IntW__LT: (IntW,IntW) -> Bits1; } from Builtin; IntW__LT(a,b) pretend Bool };
    (a: IntW) <= (b: IntW): Bool == { import { IntW__LE: (IntW,IntW) -> Bits1; } from Builtin; IntW__LE(a,b) pretend Bool };
    (a: IntW) > (b: IntW): Bool == { import { IntW__GT: (IntW,IntW) -> Bits1; } from Builtin; IntW__GT(a,b) pretend Bool };
    (a: IntW) >= (b: IntW): Bool == { import { IntW__GE: (IntW,IntW) -> Bits1; } from Builtin; IntW__GE(a,b) pretend Bool };
    0: NatW == { import { NatW__Zero: () -> NatW; } from Builtin; NatW__Zero() };
    1: NatW == { import { NatW__One: () -> NatW; } from Builtin; NatW__One() };
    (a: NatW) + (b: NatW): NatW == { import { NatW__Add: (NatW,NatW) -> NatW; } from Builtin; NatW__Add(a,b) };
    (a: NatW) - (b: NatW): NatW == { import { NatW__Sub: (NatW,NatW) -> NatW; } from Builtin; NatW__Sub(a,b) };
    (a: NatW) * (b: NatW): NatW == { import { NatW__Mul: (NatW,NatW) -> NatW; } from Builtin; NatW__Mul(a,b) };
    (a: NatW) quo (b: NatW): NatW == { import { NatW__Quo: (NatW,NatW) -> NatW; } from Builtin; NatW__Quo(a,b) };
    (a: NatW) rem (b: NatW): NatW == { import { NatW__Rem: (NatW,NatW) -> NatW; } from Builtin; NatW__Rem(a,b) };
    (a: NatW) mod (b: NatW): NatW == { import { NatW__Mod: (NatW,NatW) -> NatW; } from Builtin; NatW__Mod(a,b) };
    (a: NatW) = (b: NatW): Bool == { import { NatW__EQ: (NatW,NatW) -> Bits1; } from Builtin; NatW__EQ(a,b) pretend Bool };
    (a: NatW) ~= (b: NatW): Bool == { import { NatW__NE: (NatW,NatW) -> Bits1; } from Builtin; NatW__NE(a,b) pretend Bool };
    (a: NatW) < (b: NatW): Bool == { import { NatW__LT: (NatW,NatW) -> Bits1; } from Builtin; NatW__LT(a,b) pretend Bool };
    (a: NatW) <= (b: NatW): Bool == { import { NatW__LE: (NatW,NatW) -> Bits1; } from Builtin; NatW__LE(a,b) pretend Bool };
    (a: NatW) > (b: NatW): Bool == { import { NatW__GT: (NatW,NatW) -> Bits1; } from Builtin; NatW__GT(a,b) pretend Bool };
    (a: NatW) >= (b: NatW): Bool == { import { NatW__GE: (NatW,NatW) -> Bits1; } from Builtin; NatW__GE(a,b) pretend Bool };
    (a: FloW) + (b: FloW): FloW == { import { FloW__Add: (FloW,FloW) -> FloW; } from Builtin; FloW__Add(a,b) };
    (a: FloW) - (b: FloW): FloW == { import { FloW__Sub: (FloW,FloW) -> FloW; } from Builtin; FloW__Sub(a,b) };
    (a: FloW) * (b: FloW): FloW == { import { FloW__Mul: (FloW,FloW) -> FloW; } from Builtin; FloW__Mul(a,b) };
    (a: FloW) = (b: FloW): Bool == { import { FloW__EQ: (FloW,FloW) -> Bits1; } from Builtin; FloW__EQ(a,b) pretend Bool };
    (a: FloW) ~= (b: FloW): Bool == { import { FloW__NE: (FloW,FloW) -> Bits1; } from Builtin; FloW__NE(a,b) pretend Bool };
    (a: FloW) < (b: FloW): Bool == { import { FloW__LT: (FloW,FloW) -> Bits1; } from Builtin; FloW__LT(a,b) pretend Bool };
    (a: FloW) <= (b: FloW): Bool == { import { FloW__LE: (FloW,FloW) -> Bits1; } from Builtin; FloW__LE(a,b) pretend Bool };
    (a: FloW) > (b: FloW): Bool == { import { FloW__GT: (FloW,FloW) -> Bits1; } from Builtin; FloW__GT(a,b) pretend Bool };
    (a: FloW) >= (b: FloW): Bool == { import { FloW__GE: (FloW,FloW) -> Bits1; } from Builtin; FloW__GE(a,b) pretend Bool };
    (a: Bool) = (b: Bool): Bool == { import { BoolEQ: (Bool,Bool) -> Bool; } from Builtin; BoolEQ(a,b) };
    (a: Bool) ~= (b: Bool): Bool == { import { BoolNE: (Bool,Bool) -> Bool; } from Builtin; BoolNE(a,b) };
    test(a: Bool): Boolean == a pretend Boolean;
    false: Bool == { import { BoolFalse: () -> Bool; } from Builtin; BoolFalse() };
    true: Bool == { import { BoolTrue: () -> Bool; } from Builtin; BoolTrue() };
    ~(a: Bool): Bool == { import { BoolNot: Bool -> Bool; } from Builtin; BoolNot(a) };
    (a: Bool) /\ (b: Bool): Bool == { import { BoolAnd: (Bool, Bool) -> Bool; } from Builtin; BoolAnd(a,b) };
    (a: Bool) \/ (b: Bool): Bool == { import { BoolOr: (Bool, Bool) -> Bool; } from Builtin; BoolOr(a,b) };
    toWord(a: NatW): Word == { a pretend Word };
    fromWord(a: Word): NatW == { a pretend NatW };
    bool(a: Bits1): Bool == { a pretend Bool };
    bits(a: Bool): Bits1 == { a pretend Bits1 };
}

-- Canonical scalar operations: signatures are resolved from the live FOAM
-- descriptors. Predicates return Bits1; Cmp/Classify and rounding modes use IntW.
-- Chk returns (value, valid Bits1). Rnd is an operand, never persistent FP state.
-- MulAdd is fused; MinVal is the lowest finite value, not historical float Min.
-- Chain64 results are low-first; AddStep/SubStep take carry/borrow FIRST.
-- Chain64 AddStep/SubStep accept full-word carry/borrow values; results may be 2.
-- BitsN AddCarry/SubBorrow take and return Bits1, including at widths1 and128.
-- Import MachineNewScalarOperations from Builtin, after importing MachineNew.
define MachineNewScalarOperations: Category == with {
    -- Bits1
    Bits1__AddCarry: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__AddCarry: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew, ChainHint$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__AddCarry: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__SubBorrow: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__SubBorrow: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew, ChainHint$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__SubBorrow: (Bits1$MachineNew, Bits1$MachineNew, Bits1$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits1$MachineNew, Bits1$MachineNew);
    Bits1__Not: Bits1$MachineNew -> Bits1$MachineNew;
    Bits1__And: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Or: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Xor: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__AndNot: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__OrNot: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Nand: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Nor: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Xnor: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__ShL: (Bits1$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Bits1__ShR: (Bits1$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Bits1__RotL: (Bits1$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Bits1__RotR: (Bits1$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Bits1__EQ: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__NE: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Zero: () -> Bits1$MachineNew;
    Bits1__Ones: () -> Bits1$MachineNew;
    Bits1__Compress: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Expand: (Bits1$MachineNew, Bits1$MachineNew) -> Bits1$MachineNew;
    Bits1__Reverse1: Bits1$MachineNew -> Bits1$MachineNew;
    -- Bits2
    Bits2__AddCarry: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__AddCarry: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew, ChainHint$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__AddCarry: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__SubBorrow: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__SubBorrow: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew, ChainHint$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__SubBorrow: (Bits1$MachineNew, Bits2$MachineNew, Bits2$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits2$MachineNew, Bits1$MachineNew);
    Bits2__Not: Bits2$MachineNew -> Bits2$MachineNew;
    Bits2__And: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Or: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Xor: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__AndNot: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__OrNot: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Nand: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Nor: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Xnor: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__ShL: (Bits2$MachineNew, Nat64$MachineNew) -> Bits2$MachineNew;
    Bits2__ShR: (Bits2$MachineNew, Nat64$MachineNew) -> Bits2$MachineNew;
    Bits2__RotL: (Bits2$MachineNew, Nat64$MachineNew) -> Bits2$MachineNew;
    Bits2__RotR: (Bits2$MachineNew, Nat64$MachineNew) -> Bits2$MachineNew;
    Bits2__EQ: (Bits2$MachineNew, Bits2$MachineNew) -> Bits1$MachineNew;
    Bits2__NE: (Bits2$MachineNew, Bits2$MachineNew) -> Bits1$MachineNew;
    Bits2__Zero: () -> Bits2$MachineNew;
    Bits2__Ones: () -> Bits2$MachineNew;
    Bits2__Compress: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Expand: (Bits2$MachineNew, Bits2$MachineNew) -> Bits2$MachineNew;
    Bits2__Reverse1: Bits2$MachineNew -> Bits2$MachineNew;
    Bits2__Concat: (Bits1$MachineNew, Bits1$MachineNew) -> Bits2$MachineNew;
    -- Bits4
    Bits4__AddCarry: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__AddCarry: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew, ChainHint$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__AddCarry: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__SubBorrow: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__SubBorrow: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew, ChainHint$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__SubBorrow: (Bits1$MachineNew, Bits4$MachineNew, Bits4$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits4$MachineNew, Bits1$MachineNew);
    Bits4__Not: Bits4$MachineNew -> Bits4$MachineNew;
    Bits4__And: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Or: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Xor: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__AndNot: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__OrNot: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Nand: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Nor: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Xnor: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__ShL: (Bits4$MachineNew, Nat64$MachineNew) -> Bits4$MachineNew;
    Bits4__ShR: (Bits4$MachineNew, Nat64$MachineNew) -> Bits4$MachineNew;
    Bits4__RotL: (Bits4$MachineNew, Nat64$MachineNew) -> Bits4$MachineNew;
    Bits4__RotR: (Bits4$MachineNew, Nat64$MachineNew) -> Bits4$MachineNew;
    Bits4__EQ: (Bits4$MachineNew, Bits4$MachineNew) -> Bits1$MachineNew;
    Bits4__NE: (Bits4$MachineNew, Bits4$MachineNew) -> Bits1$MachineNew;
    Bits4__Zero: () -> Bits4$MachineNew;
    Bits4__Ones: () -> Bits4$MachineNew;
    Bits4__Compress: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Expand: (Bits4$MachineNew, Bits4$MachineNew) -> Bits4$MachineNew;
    Bits4__Reverse1: Bits4$MachineNew -> Bits4$MachineNew;
    Bits4__Concat: (Bits2$MachineNew, Bits2$MachineNew) -> Bits4$MachineNew;
    -- Bits8
    Bits8__AddCarry: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__AddCarry: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew, ChainHint$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__AddCarry: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__SubBorrow: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__SubBorrow: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew, ChainHint$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__SubBorrow: (Bits1$MachineNew, Bits8$MachineNew, Bits8$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits8$MachineNew, Bits1$MachineNew);
    Bits8__Not: Bits8$MachineNew -> Bits8$MachineNew;
    Bits8__And: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Or: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Xor: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__AndNot: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__OrNot: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Nand: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Nor: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Xnor: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__ShL: (Bits8$MachineNew, Nat64$MachineNew) -> Bits8$MachineNew;
    Bits8__ShR: (Bits8$MachineNew, Nat64$MachineNew) -> Bits8$MachineNew;
    Bits8__RotL: (Bits8$MachineNew, Nat64$MachineNew) -> Bits8$MachineNew;
    Bits8__RotR: (Bits8$MachineNew, Nat64$MachineNew) -> Bits8$MachineNew;
    Bits8__EQ: (Bits8$MachineNew, Bits8$MachineNew) -> Bits1$MachineNew;
    Bits8__NE: (Bits8$MachineNew, Bits8$MachineNew) -> Bits1$MachineNew;
    Bits8__Zero: () -> Bits8$MachineNew;
    Bits8__Ones: () -> Bits8$MachineNew;
    Bits8__Compress: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Expand: (Bits8$MachineNew, Bits8$MachineNew) -> Bits8$MachineNew;
    Bits8__Reverse1: Bits8$MachineNew -> Bits8$MachineNew;
    Bits8__Reverse8: Bits8$MachineNew -> Bits8$MachineNew;
    Bits8__Concat: (Bits4$MachineNew, Bits4$MachineNew) -> Bits8$MachineNew;
    -- Bits16
    Bits16__AddCarry: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__AddCarry: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew, ChainHint$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__AddCarry: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__SubBorrow: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__SubBorrow: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew, ChainHint$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__SubBorrow: (Bits1$MachineNew, Bits16$MachineNew, Bits16$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits16$MachineNew, Bits1$MachineNew);
    Bits16__Not: Bits16$MachineNew -> Bits16$MachineNew;
    Bits16__And: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Or: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Xor: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__AndNot: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__OrNot: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Nand: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Nor: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Xnor: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__ShL: (Bits16$MachineNew, Nat64$MachineNew) -> Bits16$MachineNew;
    Bits16__ShR: (Bits16$MachineNew, Nat64$MachineNew) -> Bits16$MachineNew;
    Bits16__RotL: (Bits16$MachineNew, Nat64$MachineNew) -> Bits16$MachineNew;
    Bits16__RotR: (Bits16$MachineNew, Nat64$MachineNew) -> Bits16$MachineNew;
    Bits16__EQ: (Bits16$MachineNew, Bits16$MachineNew) -> Bits1$MachineNew;
    Bits16__NE: (Bits16$MachineNew, Bits16$MachineNew) -> Bits1$MachineNew;
    Bits16__Zero: () -> Bits16$MachineNew;
    Bits16__Ones: () -> Bits16$MachineNew;
    Bits16__Compress: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Expand: (Bits16$MachineNew, Bits16$MachineNew) -> Bits16$MachineNew;
    Bits16__Reverse1: Bits16$MachineNew -> Bits16$MachineNew;
    Bits16__Reverse8: Bits16$MachineNew -> Bits16$MachineNew;
    Bits16__Concat: (Bits8$MachineNew, Bits8$MachineNew) -> Bits16$MachineNew;
    -- Bits32
    Bits32__AddCarry: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__AddCarry: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__AddCarry: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__SubBorrow: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__SubBorrow: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__SubBorrow: (Bits1$MachineNew, Bits32$MachineNew, Bits32$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits32$MachineNew, Bits1$MachineNew);
    Bits32__Not: Bits32$MachineNew -> Bits32$MachineNew;
    Bits32__And: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Or: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Xor: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__AndNot: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__OrNot: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Nand: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Nor: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Xnor: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__ShL: (Bits32$MachineNew, Nat64$MachineNew) -> Bits32$MachineNew;
    Bits32__ShR: (Bits32$MachineNew, Nat64$MachineNew) -> Bits32$MachineNew;
    Bits32__RotL: (Bits32$MachineNew, Nat64$MachineNew) -> Bits32$MachineNew;
    Bits32__RotR: (Bits32$MachineNew, Nat64$MachineNew) -> Bits32$MachineNew;
    Bits32__EQ: (Bits32$MachineNew, Bits32$MachineNew) -> Bits1$MachineNew;
    Bits32__NE: (Bits32$MachineNew, Bits32$MachineNew) -> Bits1$MachineNew;
    Bits32__Zero: () -> Bits32$MachineNew;
    Bits32__Ones: () -> Bits32$MachineNew;
    Bits32__Compress: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Expand: (Bits32$MachineNew, Bits32$MachineNew) -> Bits32$MachineNew;
    Bits32__Reverse1: Bits32$MachineNew -> Bits32$MachineNew;
    Bits32__Reverse8: Bits32$MachineNew -> Bits32$MachineNew;
    Bits32__Concat: (Bits16$MachineNew, Bits16$MachineNew) -> Bits32$MachineNew;
    -- Bits64
    Bits64__AddCarry: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__AddCarry: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__AddCarry: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__SubBorrow: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__SubBorrow: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__SubBorrow: (Bits1$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits1$MachineNew);
    Bits64__Not: Bits64$MachineNew -> Bits64$MachineNew;
    Bits64__And: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Or: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Xor: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__AndNot: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__OrNot: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Nand: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Nor: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Xnor: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__ShL: (Bits64$MachineNew, Nat64$MachineNew) -> Bits64$MachineNew;
    Bits64__ShR: (Bits64$MachineNew, Nat64$MachineNew) -> Bits64$MachineNew;
    Bits64__RotL: (Bits64$MachineNew, Nat64$MachineNew) -> Bits64$MachineNew;
    Bits64__RotR: (Bits64$MachineNew, Nat64$MachineNew) -> Bits64$MachineNew;
    Bits64__EQ: (Bits64$MachineNew, Bits64$MachineNew) -> Bits1$MachineNew;
    Bits64__NE: (Bits64$MachineNew, Bits64$MachineNew) -> Bits1$MachineNew;
    Bits64__Zero: () -> Bits64$MachineNew;
    Bits64__Ones: () -> Bits64$MachineNew;
    Bits64__Compress: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Expand: (Bits64$MachineNew, Bits64$MachineNew) -> Bits64$MachineNew;
    Bits64__Reverse1: Bits64$MachineNew -> Bits64$MachineNew;
    Bits64__Reverse8: Bits64$MachineNew -> Bits64$MachineNew;
    Bits64__Concat: (Bits32$MachineNew, Bits32$MachineNew) -> Bits64$MachineNew;
    -- Bits128
    Bits128__AddCarry: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__AddCarry: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew, ChainHint$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__AddCarry: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__SubBorrow: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__SubBorrow: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew, ChainHint$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__SubBorrow: (Bits1$MachineNew, Bits128$MachineNew, Bits128$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits128$MachineNew, Bits1$MachineNew);
    Bits128__Not: Bits128$MachineNew -> Bits128$MachineNew;
    Bits128__And: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Or: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Xor: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__AndNot: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__OrNot: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Nand: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Nor: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Xnor: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__ShL: (Bits128$MachineNew, Nat64$MachineNew) -> Bits128$MachineNew;
    Bits128__ShR: (Bits128$MachineNew, Nat64$MachineNew) -> Bits128$MachineNew;
    Bits128__RotL: (Bits128$MachineNew, Nat64$MachineNew) -> Bits128$MachineNew;
    Bits128__RotR: (Bits128$MachineNew, Nat64$MachineNew) -> Bits128$MachineNew;
    Bits128__EQ: (Bits128$MachineNew, Bits128$MachineNew) -> Bits1$MachineNew;
    Bits128__NE: (Bits128$MachineNew, Bits128$MachineNew) -> Bits1$MachineNew;
    Bits128__Zero: () -> Bits128$MachineNew;
    Bits128__Ones: () -> Bits128$MachineNew;
    Bits128__Compress: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Expand: (Bits128$MachineNew, Bits128$MachineNew) -> Bits128$MachineNew;
    Bits128__Reverse1: Bits128$MachineNew -> Bits128$MachineNew;
    Bits128__Reverse8: Bits128$MachineNew -> Bits128$MachineNew;
    Bits128__Concat: (Bits64$MachineNew, Bits64$MachineNew) -> Bits128$MachineNew;
    -- Int1
    Int1__Cmp: (Int1$MachineNew, Int1$MachineNew) -> IntW$MachineNew;
    Int1__EQ: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__NE: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__LT: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__LE: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__GT: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__GE: (Int1$MachineNew, Int1$MachineNew) -> Bits1$MachineNew;
    Int1__IsZero: Int1$MachineNew -> Bits1$MachineNew;
    Int1__IsNeg: Int1$MachineNew -> Bits1$MachineNew;
    Int1__IsPos: Int1$MachineNew -> Bits1$MachineNew;
    Int1__MinVal: () -> Int1$MachineNew;
    Int1__MaxVal: () -> Int1$MachineNew;
    -- Int2
    Int2__Cmp: (Int2$MachineNew, Int2$MachineNew) -> IntW$MachineNew;
    Int2__EQ: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__NE: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__LT: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__LE: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__GT: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__GE: (Int2$MachineNew, Int2$MachineNew) -> Bits1$MachineNew;
    Int2__IsZero: Int2$MachineNew -> Bits1$MachineNew;
    Int2__IsNeg: Int2$MachineNew -> Bits1$MachineNew;
    Int2__IsPos: Int2$MachineNew -> Bits1$MachineNew;
    Int2__MinVal: () -> Int2$MachineNew;
    Int2__MaxVal: () -> Int2$MachineNew;
    -- Int4
    Int4__Cmp: (Int4$MachineNew, Int4$MachineNew) -> IntW$MachineNew;
    Int4__EQ: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__NE: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__LT: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__LE: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__GT: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__GE: (Int4$MachineNew, Int4$MachineNew) -> Bits1$MachineNew;
    Int4__IsZero: Int4$MachineNew -> Bits1$MachineNew;
    Int4__IsNeg: Int4$MachineNew -> Bits1$MachineNew;
    Int4__IsPos: Int4$MachineNew -> Bits1$MachineNew;
    Int4__MinVal: () -> Int4$MachineNew;
    Int4__MaxVal: () -> Int4$MachineNew;
    -- Int8
    Int8__Cmp: (Int8$MachineNew, Int8$MachineNew) -> IntW$MachineNew;
    Int8__EQ: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__NE: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__LT: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__LE: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__GT: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__GE: (Int8$MachineNew, Int8$MachineNew) -> Bits1$MachineNew;
    Int8__IsZero: Int8$MachineNew -> Bits1$MachineNew;
    Int8__IsNeg: Int8$MachineNew -> Bits1$MachineNew;
    Int8__IsPos: Int8$MachineNew -> Bits1$MachineNew;
    Int8__MinVal: () -> Int8$MachineNew;
    Int8__MaxVal: () -> Int8$MachineNew;
    -- Int16
    Int16__Add: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Sub: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Mul: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Div: (Int16$MachineNew, Int16$MachineNew) -> (Int16$MachineNew, Int16$MachineNew);
    Int16__Neg: Int16$MachineNew -> Int16$MachineNew;
    Int16__Abs: Int16$MachineNew -> Int16$MachineNew;
    Int16__Min: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Max: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Quo: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Rem: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Mod: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__Cmp: (Int16$MachineNew, Int16$MachineNew) -> IntW$MachineNew;
    Int16__EQ: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__NE: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__LT: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__LE: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__GT: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__GE: (Int16$MachineNew, Int16$MachineNew) -> Bits1$MachineNew;
    Int16__IsZero: Int16$MachineNew -> Bits1$MachineNew;
    Int16__IsNeg: Int16$MachineNew -> Bits1$MachineNew;
    Int16__IsPos: Int16$MachineNew -> Bits1$MachineNew;
    Int16__Mul2n: (Int16$MachineNew, Nat64$MachineNew) -> Int16$MachineNew;
    Int16__Quo2n: (Int16$MachineNew, Nat64$MachineNew) -> Int16$MachineNew;
    Int16__MinVal: () -> Int16$MachineNew;
    Int16__MaxVal: () -> Int16$MachineNew;
    Int16__Zero: () -> Int16$MachineNew;
    Int16__One: () -> Int16$MachineNew;
    Int16__AddSat: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__SubSat: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__MulSat: (Int16$MachineNew, Int16$MachineNew) -> Int16$MachineNew;
    Int16__NegSat: Int16$MachineNew -> Int16$MachineNew;
    Int16__AbsSat: Int16$MachineNew -> Int16$MachineNew;
    Int16__AddChk: (Int16$MachineNew, Int16$MachineNew) -> (Int16$MachineNew, Bits1$MachineNew);
    Int16__SubChk: (Int16$MachineNew, Int16$MachineNew) -> (Int16$MachineNew, Bits1$MachineNew);
    Int16__MulChk: (Int16$MachineNew, Int16$MachineNew) -> (Int16$MachineNew, Bits1$MachineNew);
    Int16__NegChk: Int16$MachineNew -> (Int16$MachineNew, Bits1$MachineNew);
    Int16__AbsChk: Int16$MachineNew -> (Int16$MachineNew, Bits1$MachineNew);
    -- Int32
    Int32__Add: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Sub: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Mul: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Div: (Int32$MachineNew, Int32$MachineNew) -> (Int32$MachineNew, Int32$MachineNew);
    Int32__Neg: Int32$MachineNew -> Int32$MachineNew;
    Int32__Abs: Int32$MachineNew -> Int32$MachineNew;
    Int32__Min: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Max: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Quo: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Rem: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Mod: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__Cmp: (Int32$MachineNew, Int32$MachineNew) -> IntW$MachineNew;
    Int32__EQ: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__NE: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__LT: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__LE: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__GT: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__GE: (Int32$MachineNew, Int32$MachineNew) -> Bits1$MachineNew;
    Int32__IsZero: Int32$MachineNew -> Bits1$MachineNew;
    Int32__IsNeg: Int32$MachineNew -> Bits1$MachineNew;
    Int32__IsPos: Int32$MachineNew -> Bits1$MachineNew;
    Int32__Mul2n: (Int32$MachineNew, Nat64$MachineNew) -> Int32$MachineNew;
    Int32__Quo2n: (Int32$MachineNew, Nat64$MachineNew) -> Int32$MachineNew;
    Int32__MinVal: () -> Int32$MachineNew;
    Int32__MaxVal: () -> Int32$MachineNew;
    Int32__Zero: () -> Int32$MachineNew;
    Int32__One: () -> Int32$MachineNew;
    Int32__AddSat: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__SubSat: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__MulSat: (Int32$MachineNew, Int32$MachineNew) -> Int32$MachineNew;
    Int32__NegSat: Int32$MachineNew -> Int32$MachineNew;
    Int32__AbsSat: Int32$MachineNew -> Int32$MachineNew;
    Int32__AddChk: (Int32$MachineNew, Int32$MachineNew) -> (Int32$MachineNew, Bits1$MachineNew);
    Int32__SubChk: (Int32$MachineNew, Int32$MachineNew) -> (Int32$MachineNew, Bits1$MachineNew);
    Int32__MulChk: (Int32$MachineNew, Int32$MachineNew) -> (Int32$MachineNew, Bits1$MachineNew);
    Int32__NegChk: Int32$MachineNew -> (Int32$MachineNew, Bits1$MachineNew);
    Int32__AbsChk: Int32$MachineNew -> (Int32$MachineNew, Bits1$MachineNew);
    -- Int64
    Int64__Add: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Sub: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Mul: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Div: (Int64$MachineNew, Int64$MachineNew) -> (Int64$MachineNew, Int64$MachineNew);
    Int64__Neg: Int64$MachineNew -> Int64$MachineNew;
    Int64__Abs: Int64$MachineNew -> Int64$MachineNew;
    Int64__Min: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Max: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Quo: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Rem: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Mod: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__Cmp: (Int64$MachineNew, Int64$MachineNew) -> IntW$MachineNew;
    Int64__EQ: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__NE: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__LT: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__LE: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__GT: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__GE: (Int64$MachineNew, Int64$MachineNew) -> Bits1$MachineNew;
    Int64__IsZero: Int64$MachineNew -> Bits1$MachineNew;
    Int64__IsNeg: Int64$MachineNew -> Bits1$MachineNew;
    Int64__IsPos: Int64$MachineNew -> Bits1$MachineNew;
    Int64__Mul2n: (Int64$MachineNew, Nat64$MachineNew) -> Int64$MachineNew;
    Int64__Quo2n: (Int64$MachineNew, Nat64$MachineNew) -> Int64$MachineNew;
    Int64__MinVal: () -> Int64$MachineNew;
    Int64__MaxVal: () -> Int64$MachineNew;
    Int64__Zero: () -> Int64$MachineNew;
    Int64__One: () -> Int64$MachineNew;
    Int64__AddSat: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__SubSat: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__MulSat: (Int64$MachineNew, Int64$MachineNew) -> Int64$MachineNew;
    Int64__NegSat: Int64$MachineNew -> Int64$MachineNew;
    Int64__AbsSat: Int64$MachineNew -> Int64$MachineNew;
    Int64__AddChk: (Int64$MachineNew, Int64$MachineNew) -> (Int64$MachineNew, Bits1$MachineNew);
    Int64__SubChk: (Int64$MachineNew, Int64$MachineNew) -> (Int64$MachineNew, Bits1$MachineNew);
    Int64__MulChk: (Int64$MachineNew, Int64$MachineNew) -> (Int64$MachineNew, Bits1$MachineNew);
    Int64__NegChk: Int64$MachineNew -> (Int64$MachineNew, Bits1$MachineNew);
    Int64__AbsChk: Int64$MachineNew -> (Int64$MachineNew, Bits1$MachineNew);
    -- Int128
    Int128__Add: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Sub: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Mul: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Div: (Int128$MachineNew, Int128$MachineNew) -> (Int128$MachineNew, Int128$MachineNew);
    Int128__Neg: Int128$MachineNew -> Int128$MachineNew;
    Int128__Abs: Int128$MachineNew -> Int128$MachineNew;
    Int128__Min: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Max: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Quo: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Rem: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Mod: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__Cmp: (Int128$MachineNew, Int128$MachineNew) -> IntW$MachineNew;
    Int128__EQ: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__NE: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__LT: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__LE: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__GT: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__GE: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
    Int128__IsZero: Int128$MachineNew -> Bits1$MachineNew;
    Int128__IsNeg: Int128$MachineNew -> Bits1$MachineNew;
    Int128__IsPos: Int128$MachineNew -> Bits1$MachineNew;
    Int128__Mul2n: (Int128$MachineNew, Nat64$MachineNew) -> Int128$MachineNew;
    Int128__Quo2n: (Int128$MachineNew, Nat64$MachineNew) -> Int128$MachineNew;
    Int128__MinVal: () -> Int128$MachineNew;
    Int128__MaxVal: () -> Int128$MachineNew;
    Int128__Zero: () -> Int128$MachineNew;
    Int128__One: () -> Int128$MachineNew;
    Int128__AddSat: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__SubSat: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__MulSat: (Int128$MachineNew, Int128$MachineNew) -> Int128$MachineNew;
    Int128__NegSat: Int128$MachineNew -> Int128$MachineNew;
    Int128__AbsSat: Int128$MachineNew -> Int128$MachineNew;
    Int128__AddChk: (Int128$MachineNew, Int128$MachineNew) -> (Int128$MachineNew, Bits1$MachineNew);
    Int128__SubChk: (Int128$MachineNew, Int128$MachineNew) -> (Int128$MachineNew, Bits1$MachineNew);
    Int128__MulChk: (Int128$MachineNew, Int128$MachineNew) -> (Int128$MachineNew, Bits1$MachineNew);
    Int128__NegChk: Int128$MachineNew -> (Int128$MachineNew, Bits1$MachineNew);
    Int128__AbsChk: Int128$MachineNew -> (Int128$MachineNew, Bits1$MachineNew);
    -- Nat1
    Nat1__Cmp: (Nat1$MachineNew, Nat1$MachineNew) -> IntW$MachineNew;
    Nat1__EQ: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__NE: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__LT: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__LE: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__GT: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__GE: (Nat1$MachineNew, Nat1$MachineNew) -> Bits1$MachineNew;
    Nat1__IsZero: Nat1$MachineNew -> Bits1$MachineNew;
    Nat1__MinVal: () -> Nat1$MachineNew;
    Nat1__MaxVal: () -> Nat1$MachineNew;
    -- Nat2
    Nat2__Cmp: (Nat2$MachineNew, Nat2$MachineNew) -> IntW$MachineNew;
    Nat2__EQ: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__NE: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__LT: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__LE: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__GT: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__GE: (Nat2$MachineNew, Nat2$MachineNew) -> Bits1$MachineNew;
    Nat2__IsZero: Nat2$MachineNew -> Bits1$MachineNew;
    Nat2__MinVal: () -> Nat2$MachineNew;
    Nat2__MaxVal: () -> Nat2$MachineNew;
    -- Nat4
    Nat4__Cmp: (Nat4$MachineNew, Nat4$MachineNew) -> IntW$MachineNew;
    Nat4__EQ: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__NE: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__LT: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__LE: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__GT: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__GE: (Nat4$MachineNew, Nat4$MachineNew) -> Bits1$MachineNew;
    Nat4__IsZero: Nat4$MachineNew -> Bits1$MachineNew;
    Nat4__MinVal: () -> Nat4$MachineNew;
    Nat4__MaxVal: () -> Nat4$MachineNew;
    -- Nat8
    Nat8__Cmp: (Nat8$MachineNew, Nat8$MachineNew) -> IntW$MachineNew;
    Nat8__EQ: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__NE: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__LT: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__LE: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__GT: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__GE: (Nat8$MachineNew, Nat8$MachineNew) -> Bits1$MachineNew;
    Nat8__IsZero: Nat8$MachineNew -> Bits1$MachineNew;
    Nat8__MinVal: () -> Nat8$MachineNew;
    Nat8__MaxVal: () -> Nat8$MachineNew;
    -- Nat16
    Nat16__Add: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Sub: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Mul: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Div: (Nat16$MachineNew, Nat16$MachineNew) -> (Nat16$MachineNew, Nat16$MachineNew);
    Nat16__Min: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Max: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Quo: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Rem: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Mod: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__Cmp: (Nat16$MachineNew, Nat16$MachineNew) -> IntW$MachineNew;
    Nat16__EQ: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__NE: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__LT: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__LE: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__GT: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__GE: (Nat16$MachineNew, Nat16$MachineNew) -> Bits1$MachineNew;
    Nat16__IsZero: Nat16$MachineNew -> Bits1$MachineNew;
    Nat16__Mul2n: (Nat16$MachineNew, Nat64$MachineNew) -> Nat16$MachineNew;
    Nat16__Quo2n: (Nat16$MachineNew, Nat64$MachineNew) -> Nat16$MachineNew;
    Nat16__MinVal: () -> Nat16$MachineNew;
    Nat16__MaxVal: () -> Nat16$MachineNew;
    Nat16__Zero: () -> Nat16$MachineNew;
    Nat16__One: () -> Nat16$MachineNew;
    Nat16__AddSat: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__SubSat: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__MulSat: (Nat16$MachineNew, Nat16$MachineNew) -> Nat16$MachineNew;
    Nat16__AddChk: (Nat16$MachineNew, Nat16$MachineNew) -> (Nat16$MachineNew, Bits1$MachineNew);
    Nat16__SubChk: (Nat16$MachineNew, Nat16$MachineNew) -> (Nat16$MachineNew, Bits1$MachineNew);
    Nat16__MulChk: (Nat16$MachineNew, Nat16$MachineNew) -> (Nat16$MachineNew, Bits1$MachineNew);
    -- Nat32
    Nat32__Add: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Sub: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Mul: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Div: (Nat32$MachineNew, Nat32$MachineNew) -> (Nat32$MachineNew, Nat32$MachineNew);
    Nat32__Min: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Max: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Quo: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Rem: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Mod: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__Cmp: (Nat32$MachineNew, Nat32$MachineNew) -> IntW$MachineNew;
    Nat32__EQ: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__NE: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__LT: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__LE: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__GT: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__GE: (Nat32$MachineNew, Nat32$MachineNew) -> Bits1$MachineNew;
    Nat32__IsZero: Nat32$MachineNew -> Bits1$MachineNew;
    Nat32__Mul2n: (Nat32$MachineNew, Nat64$MachineNew) -> Nat32$MachineNew;
    Nat32__Quo2n: (Nat32$MachineNew, Nat64$MachineNew) -> Nat32$MachineNew;
    Nat32__MinVal: () -> Nat32$MachineNew;
    Nat32__MaxVal: () -> Nat32$MachineNew;
    Nat32__Zero: () -> Nat32$MachineNew;
    Nat32__One: () -> Nat32$MachineNew;
    Nat32__AddSat: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__SubSat: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__MulSat: (Nat32$MachineNew, Nat32$MachineNew) -> Nat32$MachineNew;
    Nat32__AddChk: (Nat32$MachineNew, Nat32$MachineNew) -> (Nat32$MachineNew, Bits1$MachineNew);
    Nat32__SubChk: (Nat32$MachineNew, Nat32$MachineNew) -> (Nat32$MachineNew, Bits1$MachineNew);
    Nat32__MulChk: (Nat32$MachineNew, Nat32$MachineNew) -> (Nat32$MachineNew, Bits1$MachineNew);
    -- Nat64
    Nat64__Add: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Sub: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Mul: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Div: (Nat64$MachineNew, Nat64$MachineNew) -> (Nat64$MachineNew, Nat64$MachineNew);
    Nat64__Min: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Max: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Quo: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Rem: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Mod: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Cmp: (Nat64$MachineNew, Nat64$MachineNew) -> IntW$MachineNew;
    Nat64__EQ: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__NE: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__LT: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__LE: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__GT: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__GE: (Nat64$MachineNew, Nat64$MachineNew) -> Bits1$MachineNew;
    Nat64__IsZero: Nat64$MachineNew -> Bits1$MachineNew;
    Nat64__Mul2n: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__Quo2n: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__MinVal: () -> Nat64$MachineNew;
    Nat64__MaxVal: () -> Nat64$MachineNew;
    Nat64__Zero: () -> Nat64$MachineNew;
    Nat64__One: () -> Nat64$MachineNew;
    Nat64__AddSat: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__SubSat: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__MulSat: (Nat64$MachineNew, Nat64$MachineNew) -> Nat64$MachineNew;
    Nat64__AddChk: (Nat64$MachineNew, Nat64$MachineNew) -> (Nat64$MachineNew, Bits1$MachineNew);
    Nat64__SubChk: (Nat64$MachineNew, Nat64$MachineNew) -> (Nat64$MachineNew, Bits1$MachineNew);
    Nat64__MulChk: (Nat64$MachineNew, Nat64$MachineNew) -> (Nat64$MachineNew, Bits1$MachineNew);
    -- Nat128
    Nat128__Add: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Sub: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Mul: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Div: (Nat128$MachineNew, Nat128$MachineNew) -> (Nat128$MachineNew, Nat128$MachineNew);
    Nat128__Min: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Max: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Quo: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Rem: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Mod: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__Cmp: (Nat128$MachineNew, Nat128$MachineNew) -> IntW$MachineNew;
    Nat128__EQ: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__NE: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__LT: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__LE: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__GT: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__GE: (Nat128$MachineNew, Nat128$MachineNew) -> Bits1$MachineNew;
    Nat128__IsZero: Nat128$MachineNew -> Bits1$MachineNew;
    Nat128__Mul2n: (Nat128$MachineNew, Nat64$MachineNew) -> Nat128$MachineNew;
    Nat128__Quo2n: (Nat128$MachineNew, Nat64$MachineNew) -> Nat128$MachineNew;
    Nat128__MinVal: () -> Nat128$MachineNew;
    Nat128__MaxVal: () -> Nat128$MachineNew;
    Nat128__Zero: () -> Nat128$MachineNew;
    Nat128__One: () -> Nat128$MachineNew;
    Nat128__AddSat: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__SubSat: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__MulSat: (Nat128$MachineNew, Nat128$MachineNew) -> Nat128$MachineNew;
    Nat128__AddChk: (Nat128$MachineNew, Nat128$MachineNew) -> (Nat128$MachineNew, Bits1$MachineNew);
    Nat128__SubChk: (Nat128$MachineNew, Nat128$MachineNew) -> (Nat128$MachineNew, Bits1$MachineNew);
    Nat128__MulChk: (Nat128$MachineNew, Nat128$MachineNew) -> (Nat128$MachineNew, Bits1$MachineNew);
    -- Flo16
    Flo16__Add: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Sub: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Mul: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Div: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Neg: Flo16$MachineNew -> Flo16$MachineNew;
    Flo16__Abs: Flo16$MachineNew -> Flo16$MachineNew;
    Flo16__Sqrt: Flo16$MachineNew -> Flo16$MachineNew;
    Flo16__Next: Flo16$MachineNew -> Flo16$MachineNew;
    Flo16__Prev: Flo16$MachineNew -> Flo16$MachineNew;
    Flo16__Min: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Max: (Flo16$MachineNew, Flo16$MachineNew) -> Flo16$MachineNew;
    Flo16__Classify: Flo16$MachineNew -> IntW$MachineNew;
    Flo16__Cmp: (Flo16$MachineNew, Flo16$MachineNew) -> IntW$MachineNew;
    Flo16__EQ: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    Flo16__NE: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    Flo16__LT: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    Flo16__LE: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    Flo16__GT: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    Flo16__GE: (Flo16$MachineNew, Flo16$MachineNew) -> Bits1$MachineNew;
    -- Flo16ToFlo32
    Flo16ToFlo32: Flo16$MachineNew -> Flo32$MachineNew;
    -- Flo16
    Flo16__Zero: () -> Flo16$MachineNew;
    Flo16__One: () -> Flo16$MachineNew;
    Flo16__NegZero: () -> Flo16$MachineNew;
    Flo16__NegOne: () -> Flo16$MachineNew;
    Flo16__MinVal: () -> Flo16$MachineNew;
    Flo16__MaxVal: () -> Flo16$MachineNew;
    Flo16__Eps: () -> Flo16$MachineNew;
    Flo16__MinNorm: () -> Flo16$MachineNew;
    Flo16__IsZero: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__IsNeg: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__IsPos: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__IsFinite: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__IsInf: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__IsNaN: Flo16$MachineNew -> Bits1$MachineNew;
    Flo16__SignBit: Flo16$MachineNew -> Bits1$MachineNew;
    -- Flo16ToFlo64
    Flo16ToFlo64: Flo16$MachineNew -> Flo64$MachineNew;
    -- Flo16ToFlo128
    Flo16ToFlo128: Flo16$MachineNew -> Flo128$MachineNew;
    -- Bits16
    Bits16__BitcastFlo16: Bits16$MachineNew -> Flo16$MachineNew;
    -- Flo16
    Flo16__BitcastBits16: Flo16$MachineNew -> Bits16$MachineNew;
    -- Flo32
    Flo32__Add: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Sub: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Mul: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Div: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Neg: Flo32$MachineNew -> Flo32$MachineNew;
    Flo32__Abs: Flo32$MachineNew -> Flo32$MachineNew;
    Flo32__MulAdd: (Flo32$MachineNew, Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Sqrt: Flo32$MachineNew -> Flo32$MachineNew;
    Flo32__Min: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Max: (Flo32$MachineNew, Flo32$MachineNew) -> Flo32$MachineNew;
    Flo32__Classify: Flo32$MachineNew -> IntW$MachineNew;
    Flo32__Cmp: (Flo32$MachineNew, Flo32$MachineNew) -> IntW$MachineNew;
    Flo32__EQ: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    Flo32__NE: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    Flo32__LT: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    Flo32__LE: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    Flo32__GT: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    Flo32__GE: (Flo32$MachineNew, Flo32$MachineNew) -> Bits1$MachineNew;
    -- Flo32ToInt16
    Flo32ToInt16: Flo32$MachineNew -> Int16$MachineNew;
    -- Flo32ToNat16
    Flo32ToNat16: Flo32$MachineNew -> Nat16$MachineNew;
    -- Flo32ToInt32
    Flo32ToInt32: Flo32$MachineNew -> Int32$MachineNew;
    -- Flo32ToNat32
    Flo32ToNat32: Flo32$MachineNew -> Nat32$MachineNew;
    -- Flo32ToInt64
    Flo32ToInt64: Flo32$MachineNew -> Int64$MachineNew;
    -- Flo32ToNat64
    Flo32ToNat64: Flo32$MachineNew -> Nat64$MachineNew;
    -- Flo32ToInt128
    Flo32ToInt128: Flo32$MachineNew -> Int128$MachineNew;
    -- Flo32ToNat128
    Flo32ToNat128: Flo32$MachineNew -> Nat128$MachineNew;
    -- Flo32
    Flo32__MinVal: () -> Flo32$MachineNew;
    Flo32__IsFinite: Flo32$MachineNew -> Bits1$MachineNew;
    Flo32__IsInf: Flo32$MachineNew -> Bits1$MachineNew;
    Flo32__IsNaN: Flo32$MachineNew -> Bits1$MachineNew;
    Flo32__SignBit: Flo32$MachineNew -> Bits1$MachineNew;
    -- Flo32ToFlo16
    Flo32ToFlo16: Flo32$MachineNew -> Flo16$MachineNew;
    -- Flo32ToFlo128
    Flo32ToFlo128: Flo32$MachineNew -> Flo128$MachineNew;
    -- Bits32
    Bits32__BitcastFlo32: Bits32$MachineNew -> Flo32$MachineNew;
    -- Flo32
    Flo32__BitcastBits32: Flo32$MachineNew -> Bits32$MachineNew;
    -- Flo32ToInt16Sat
    Flo32ToInt16Sat: Flo32$MachineNew -> Int16$MachineNew;
    -- Flo32ToNat16Sat
    Flo32ToNat16Sat: Flo32$MachineNew -> Nat16$MachineNew;
    -- Flo32ToInt32Sat
    Flo32ToInt32Sat: Flo32$MachineNew -> Int32$MachineNew;
    -- Flo32ToNat32Sat
    Flo32ToNat32Sat: Flo32$MachineNew -> Nat32$MachineNew;
    -- Flo32ToInt64Sat
    Flo32ToInt64Sat: Flo32$MachineNew -> Int64$MachineNew;
    -- Flo32ToNat64Sat
    Flo32ToNat64Sat: Flo32$MachineNew -> Nat64$MachineNew;
    -- Flo32ToInt128Sat
    Flo32ToInt128Sat: Flo32$MachineNew -> Int128$MachineNew;
    -- Flo32ToNat128Sat
    Flo32ToNat128Sat: Flo32$MachineNew -> Nat128$MachineNew;
    -- Flo32ToInt16Rnd
    Flo32ToInt16Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Int16$MachineNew;
    -- Flo32ToNat16Rnd
    Flo32ToNat16Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Nat16$MachineNew;
    -- Flo32ToInt32Rnd
    Flo32ToInt32Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Int32$MachineNew;
    -- Flo32ToNat32Rnd
    Flo32ToNat32Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Nat32$MachineNew;
    -- Flo32ToInt64Rnd
    Flo32ToInt64Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Int64$MachineNew;
    -- Flo32ToNat64Rnd
    Flo32ToNat64Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Nat64$MachineNew;
    -- Flo32ToInt128Rnd
    Flo32ToInt128Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Int128$MachineNew;
    -- Flo32ToNat128Rnd
    Flo32ToNat128Rnd: (Flo32$MachineNew, IntW$MachineNew) -> Nat128$MachineNew;
    -- Flo64
    Flo64__Add: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Sub: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Mul: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Div: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Neg: Flo64$MachineNew -> Flo64$MachineNew;
    Flo64__Abs: Flo64$MachineNew -> Flo64$MachineNew;
    Flo64__MulAdd: (Flo64$MachineNew, Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Sqrt: Flo64$MachineNew -> Flo64$MachineNew;
    Flo64__Min: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Max: (Flo64$MachineNew, Flo64$MachineNew) -> Flo64$MachineNew;
    Flo64__Classify: Flo64$MachineNew -> IntW$MachineNew;
    Flo64__Cmp: (Flo64$MachineNew, Flo64$MachineNew) -> IntW$MachineNew;
    Flo64__EQ: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    Flo64__NE: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    Flo64__LT: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    Flo64__LE: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    Flo64__GT: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    Flo64__GE: (Flo64$MachineNew, Flo64$MachineNew) -> Bits1$MachineNew;
    -- Flo64ToFlo32
    Flo64ToFlo32: Flo64$MachineNew -> Flo32$MachineNew;
    -- Flo64ToInt16
    Flo64ToInt16: Flo64$MachineNew -> Int16$MachineNew;
    -- Flo64ToNat16
    Flo64ToNat16: Flo64$MachineNew -> Nat16$MachineNew;
    -- Flo64ToInt32
    Flo64ToInt32: Flo64$MachineNew -> Int32$MachineNew;
    -- Flo64ToNat32
    Flo64ToNat32: Flo64$MachineNew -> Nat32$MachineNew;
    -- Flo64ToInt64
    Flo64ToInt64: Flo64$MachineNew -> Int64$MachineNew;
    -- Flo64ToNat64
    Flo64ToNat64: Flo64$MachineNew -> Nat64$MachineNew;
    -- Flo64ToInt128
    Flo64ToInt128: Flo64$MachineNew -> Int128$MachineNew;
    -- Flo64ToNat128
    Flo64ToNat128: Flo64$MachineNew -> Nat128$MachineNew;
    -- Flo64
    Flo64__MinVal: () -> Flo64$MachineNew;
    Flo64__IsFinite: Flo64$MachineNew -> Bits1$MachineNew;
    Flo64__IsInf: Flo64$MachineNew -> Bits1$MachineNew;
    Flo64__IsNaN: Flo64$MachineNew -> Bits1$MachineNew;
    Flo64__SignBit: Flo64$MachineNew -> Bits1$MachineNew;
    -- Flo64ToFlo16
    Flo64ToFlo16: Flo64$MachineNew -> Flo16$MachineNew;
    -- Flo64ToFlo128
    Flo64ToFlo128: Flo64$MachineNew -> Flo128$MachineNew;
    -- Bits64
    Bits64__BitcastFlo64: Bits64$MachineNew -> Flo64$MachineNew;
    -- Flo64
    Flo64__BitcastBits64: Flo64$MachineNew -> Bits64$MachineNew;
    -- Flo64ToFlo32Sat
    Flo64ToFlo32Sat: Flo64$MachineNew -> Flo32$MachineNew;
    -- Flo64ToInt16Sat
    Flo64ToInt16Sat: Flo64$MachineNew -> Int16$MachineNew;
    -- Flo64ToNat16Sat
    Flo64ToNat16Sat: Flo64$MachineNew -> Nat16$MachineNew;
    -- Flo64ToInt32Sat
    Flo64ToInt32Sat: Flo64$MachineNew -> Int32$MachineNew;
    -- Flo64ToNat32Sat
    Flo64ToNat32Sat: Flo64$MachineNew -> Nat32$MachineNew;
    -- Flo64ToInt64Sat
    Flo64ToInt64Sat: Flo64$MachineNew -> Int64$MachineNew;
    -- Flo64ToNat64Sat
    Flo64ToNat64Sat: Flo64$MachineNew -> Nat64$MachineNew;
    -- Flo64ToInt128Sat
    Flo64ToInt128Sat: Flo64$MachineNew -> Int128$MachineNew;
    -- Flo64ToNat128Sat
    Flo64ToNat128Sat: Flo64$MachineNew -> Nat128$MachineNew;
    -- Flo64ToInt16Chk
    Flo64ToInt16Chk: Flo64$MachineNew -> (Int16$MachineNew, Bits1$MachineNew);
    -- Flo64ToInt32Chk
    Flo64ToInt32Chk: Flo64$MachineNew -> (Int32$MachineNew, Bits1$MachineNew);
    -- Flo64ToInt64Chk
    Flo64ToInt64Chk: Flo64$MachineNew -> (Int64$MachineNew, Bits1$MachineNew);
    -- Flo64ToInt128Chk
    Flo64ToInt128Chk: Flo64$MachineNew -> (Int128$MachineNew, Bits1$MachineNew);
    -- Flo64ToFlo32Rnd
    Flo64ToFlo32Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Flo64ToInt16Rnd
    Flo64ToInt16Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Int16$MachineNew;
    -- Flo64ToNat16Rnd
    Flo64ToNat16Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Nat16$MachineNew;
    -- Flo64ToInt32Rnd
    Flo64ToInt32Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Int32$MachineNew;
    -- Flo64ToNat32Rnd
    Flo64ToNat32Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Nat32$MachineNew;
    -- Flo64ToInt64Rnd
    Flo64ToInt64Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Int64$MachineNew;
    -- Flo64ToNat64Rnd
    Flo64ToNat64Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Nat64$MachineNew;
    -- Flo64ToInt128Rnd
    Flo64ToInt128Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Int128$MachineNew;
    -- Flo64ToNat128Rnd
    Flo64ToNat128Rnd: (Flo64$MachineNew, IntW$MachineNew) -> Nat128$MachineNew;
    -- Flo128
    Flo128__Add: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Sub: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Mul: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Div: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Neg: Flo128$MachineNew -> Flo128$MachineNew;
    Flo128__Abs: Flo128$MachineNew -> Flo128$MachineNew;
    Flo128__Sqrt: Flo128$MachineNew -> Flo128$MachineNew;
    Flo128__Next: Flo128$MachineNew -> Flo128$MachineNew;
    Flo128__Prev: Flo128$MachineNew -> Flo128$MachineNew;
    Flo128__Min: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Max: (Flo128$MachineNew, Flo128$MachineNew) -> Flo128$MachineNew;
    Flo128__Classify: Flo128$MachineNew -> IntW$MachineNew;
    Flo128__Cmp: (Flo128$MachineNew, Flo128$MachineNew) -> IntW$MachineNew;
    Flo128__EQ: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    Flo128__NE: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    Flo128__LT: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    Flo128__LE: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    Flo128__GT: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    Flo128__GE: (Flo128$MachineNew, Flo128$MachineNew) -> Bits1$MachineNew;
    -- Flo128ToInt16
    Flo128ToInt16: Flo128$MachineNew -> Int16$MachineNew;
    -- Flo128ToNat16
    Flo128ToNat16: Flo128$MachineNew -> Nat16$MachineNew;
    -- Flo128ToInt32
    Flo128ToInt32: Flo128$MachineNew -> Int32$MachineNew;
    -- Flo128ToNat32
    Flo128ToNat32: Flo128$MachineNew -> Nat32$MachineNew;
    -- Flo128ToInt64
    Flo128ToInt64: Flo128$MachineNew -> Int64$MachineNew;
    -- Flo128ToNat64
    Flo128ToNat64: Flo128$MachineNew -> Nat64$MachineNew;
    -- Flo128ToInt128
    Flo128ToInt128: Flo128$MachineNew -> Int128$MachineNew;
    -- Flo128ToNat128
    Flo128ToNat128: Flo128$MachineNew -> Nat128$MachineNew;
    -- Flo128
    Flo128__Zero: () -> Flo128$MachineNew;
    Flo128__One: () -> Flo128$MachineNew;
    Flo128__NegZero: () -> Flo128$MachineNew;
    Flo128__NegOne: () -> Flo128$MachineNew;
    Flo128__MinVal: () -> Flo128$MachineNew;
    Flo128__MaxVal: () -> Flo128$MachineNew;
    Flo128__Eps: () -> Flo128$MachineNew;
    Flo128__MinNorm: () -> Flo128$MachineNew;
    Flo128__MinSub: () -> Flo128$MachineNew;
    Flo128__PosInf: () -> Flo128$MachineNew;
    Flo128__NegInf: () -> Flo128$MachineNew;
    Flo128__QNaN: () -> Flo128$MachineNew;
    Flo128__IsZero: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__IsNeg: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__IsPos: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__IsFinite: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__IsInf: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__IsNaN: Flo128$MachineNew -> Bits1$MachineNew;
    Flo128__SignBit: Flo128$MachineNew -> Bits1$MachineNew;
    -- Flo128ToFlo16
    Flo128ToFlo16: Flo128$MachineNew -> Flo16$MachineNew;
    -- Flo128ToFlo32
    Flo128ToFlo32: Flo128$MachineNew -> Flo32$MachineNew;
    -- Flo128ToFlo64
    Flo128ToFlo64: Flo128$MachineNew -> Flo64$MachineNew;
    -- Bits128
    Bits128__BitcastFlo128: Bits128$MachineNew -> Flo128$MachineNew;
    -- Flo128
    Flo128__BitcastBits128: Flo128$MachineNew -> Bits128$MachineNew;
    -- Char32
    Char32__EQ: (Char32$MachineNew, Char32$MachineNew) -> Bits1$MachineNew;
    Char32__NE: (Char32$MachineNew, Char32$MachineNew) -> Bits1$MachineNew;
    Char32__LT: (Char32$MachineNew, Char32$MachineNew) -> Bits1$MachineNew;
    Char32__LE: (Char32$MachineNew, Char32$MachineNew) -> Bits1$MachineNew;
    Char32__Valid: Char32$MachineNew -> Bits1$MachineNew;
    -- Chain64
    Chain64__AddStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__AddStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__AddStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__SubStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__SubStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__SubStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulLoHI: (Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulLoHI: (Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulAdd: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulAdd: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulAdd: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulSub: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulSub: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__MulSub: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivStep: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivLoHI: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivLoHI: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew);
    Chain64__DivLoHI: (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew, Bits32$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew, Bits64$MachineNew);
    Chain64__ShLLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__ShLLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__ShRLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__ShRLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__SarLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    Chain64__SarLoHI: (Bits64$MachineNew, Bits64$MachineNew, Nat64$MachineNew, ChainHint$MachineNew) -> (Bits64$MachineNew, Bits64$MachineNew);
    -- Bits2
    Bits2__Trunc1: Bits2$MachineNew -> Bits1$MachineNew;
    -- Bits4
    Bits4__Trunc1: Bits4$MachineNew -> Bits1$MachineNew;
    -- Bits8
    Bits8__Trunc1: Bits8$MachineNew -> Bits1$MachineNew;
    -- Bits16
    Bits16__Trunc1: Bits16$MachineNew -> Bits1$MachineNew;
    -- Bits32
    Bits32__Trunc1: Bits32$MachineNew -> Bits1$MachineNew;
    -- Bits64
    Bits64__Trunc1: Bits64$MachineNew -> Bits1$MachineNew;
    -- Bits128
    Bits128__Trunc1: Bits128$MachineNew -> Bits1$MachineNew;
    -- Convert1
    Convert1__IntToNatSat: Int1$MachineNew -> Nat1$MachineNew;
    Convert1__NatToIntSat: Nat1$MachineNew -> Int1$MachineNew;
    -- Convert2
    Convert2__SignExtend1: Bits1$MachineNew -> Bits2$MachineNew;
    Convert2__ZeroExtend1: Bits1$MachineNew -> Bits2$MachineNew;
    -- Bits4
    Bits4__Trunc2: Bits4$MachineNew -> Bits2$MachineNew;
    -- Bits8
    Bits8__Trunc2: Bits8$MachineNew -> Bits2$MachineNew;
    -- Bits16
    Bits16__Trunc2: Bits16$MachineNew -> Bits2$MachineNew;
    -- Bits32
    Bits32__Trunc2: Bits32$MachineNew -> Bits2$MachineNew;
    -- Bits64
    Bits64__Trunc2: Bits64$MachineNew -> Bits2$MachineNew;
    -- Bits128
    Bits128__Trunc2: Bits128$MachineNew -> Bits2$MachineNew;
    -- Int1ToInt2
    Int1ToInt2: Int1$MachineNew -> Int2$MachineNew;
    -- Nat1ToNat2
    Nat1ToNat2: Nat1$MachineNew -> Nat2$MachineNew;
    -- Nat1ToInt2
    Nat1ToInt2: Nat1$MachineNew -> Int2$MachineNew;
    -- Convert2
    Convert2__IntToNatSat: Int2$MachineNew -> Nat2$MachineNew;
    Convert2__NatToIntSat: Nat2$MachineNew -> Int2$MachineNew;
    -- Convert4
    Convert4__SignExtend1: Bits1$MachineNew -> Bits4$MachineNew;
    Convert4__SignExtend2: Bits2$MachineNew -> Bits4$MachineNew;
    Convert4__ZeroExtend1: Bits1$MachineNew -> Bits4$MachineNew;
    Convert4__ZeroExtend2: Bits2$MachineNew -> Bits4$MachineNew;
    -- Bits8
    Bits8__Trunc4: Bits8$MachineNew -> Bits4$MachineNew;
    -- Bits16
    Bits16__Trunc4: Bits16$MachineNew -> Bits4$MachineNew;
    -- Bits32
    Bits32__Trunc4: Bits32$MachineNew -> Bits4$MachineNew;
    -- Bits64
    Bits64__Trunc4: Bits64$MachineNew -> Bits4$MachineNew;
    -- Bits128
    Bits128__Trunc4: Bits128$MachineNew -> Bits4$MachineNew;
    -- Int1ToInt4
    Int1ToInt4: Int1$MachineNew -> Int4$MachineNew;
    -- Int2ToInt4
    Int2ToInt4: Int2$MachineNew -> Int4$MachineNew;
    -- Nat1ToNat4
    Nat1ToNat4: Nat1$MachineNew -> Nat4$MachineNew;
    -- Nat2ToNat4
    Nat2ToNat4: Nat2$MachineNew -> Nat4$MachineNew;
    -- Nat1ToInt4
    Nat1ToInt4: Nat1$MachineNew -> Int4$MachineNew;
    -- Nat2ToInt4
    Nat2ToInt4: Nat2$MachineNew -> Int4$MachineNew;
    -- Convert4
    Convert4__IntToNatSat: Int4$MachineNew -> Nat4$MachineNew;
    Convert4__NatToIntSat: Nat4$MachineNew -> Int4$MachineNew;
    -- Convert8
    Convert8__SignExtend1: Bits1$MachineNew -> Bits8$MachineNew;
    Convert8__SignExtend2: Bits2$MachineNew -> Bits8$MachineNew;
    Convert8__SignExtend4: Bits4$MachineNew -> Bits8$MachineNew;
    Convert8__ZeroExtend1: Bits1$MachineNew -> Bits8$MachineNew;
    Convert8__ZeroExtend2: Bits2$MachineNew -> Bits8$MachineNew;
    Convert8__ZeroExtend4: Bits4$MachineNew -> Bits8$MachineNew;
    -- Bits16
    Bits16__Trunc8: Bits16$MachineNew -> Bits8$MachineNew;
    -- Bits32
    Bits32__Trunc8: Bits32$MachineNew -> Bits8$MachineNew;
    -- Bits64
    Bits64__Trunc8: Bits64$MachineNew -> Bits8$MachineNew;
    -- Bits128
    Bits128__Trunc8: Bits128$MachineNew -> Bits8$MachineNew;
    -- Int1ToInt8
    Int1ToInt8: Int1$MachineNew -> Int8$MachineNew;
    -- Int2ToInt8
    Int2ToInt8: Int2$MachineNew -> Int8$MachineNew;
    -- Int4ToInt8
    Int4ToInt8: Int4$MachineNew -> Int8$MachineNew;
    -- Nat1ToNat8
    Nat1ToNat8: Nat1$MachineNew -> Nat8$MachineNew;
    -- Nat2ToNat8
    Nat2ToNat8: Nat2$MachineNew -> Nat8$MachineNew;
    -- Nat4ToNat8
    Nat4ToNat8: Nat4$MachineNew -> Nat8$MachineNew;
    -- Nat1ToInt8
    Nat1ToInt8: Nat1$MachineNew -> Int8$MachineNew;
    -- Nat2ToInt8
    Nat2ToInt8: Nat2$MachineNew -> Int8$MachineNew;
    -- Nat4ToInt8
    Nat4ToInt8: Nat4$MachineNew -> Int8$MachineNew;
    -- Convert8
    Convert8__IntToNatSat: Int8$MachineNew -> Nat8$MachineNew;
    Convert8__NatToIntSat: Nat8$MachineNew -> Int8$MachineNew;
    -- Convert16
    Convert16__SignExtend1: Bits1$MachineNew -> Bits16$MachineNew;
    Convert16__SignExtend2: Bits2$MachineNew -> Bits16$MachineNew;
    Convert16__SignExtend4: Bits4$MachineNew -> Bits16$MachineNew;
    Convert16__SignExtend8: Bits8$MachineNew -> Bits16$MachineNew;
    Convert16__ZeroExtend1: Bits1$MachineNew -> Bits16$MachineNew;
    Convert16__ZeroExtend2: Bits2$MachineNew -> Bits16$MachineNew;
    Convert16__ZeroExtend4: Bits4$MachineNew -> Bits16$MachineNew;
    Convert16__ZeroExtend8: Bits8$MachineNew -> Bits16$MachineNew;
    -- Bits32
    Bits32__Trunc16: Bits32$MachineNew -> Bits16$MachineNew;
    -- Bits64
    Bits64__Trunc16: Bits64$MachineNew -> Bits16$MachineNew;
    -- Bits128
    Bits128__Trunc16: Bits128$MachineNew -> Bits16$MachineNew;
    -- Int1ToInt16
    Int1ToInt16: Int1$MachineNew -> Int16$MachineNew;
    -- Int2ToInt16
    Int2ToInt16: Int2$MachineNew -> Int16$MachineNew;
    -- Int4ToInt16
    Int4ToInt16: Int4$MachineNew -> Int16$MachineNew;
    -- Int8ToInt16
    Int8ToInt16: Int8$MachineNew -> Int16$MachineNew;
    -- Nat1ToNat16
    Nat1ToNat16: Nat1$MachineNew -> Nat16$MachineNew;
    -- Nat2ToNat16
    Nat2ToNat16: Nat2$MachineNew -> Nat16$MachineNew;
    -- Nat4ToNat16
    Nat4ToNat16: Nat4$MachineNew -> Nat16$MachineNew;
    -- Nat8ToNat16
    Nat8ToNat16: Nat8$MachineNew -> Nat16$MachineNew;
    -- Nat1ToInt16
    Nat1ToInt16: Nat1$MachineNew -> Int16$MachineNew;
    -- Nat2ToInt16
    Nat2ToInt16: Nat2$MachineNew -> Int16$MachineNew;
    -- Nat4ToInt16
    Nat4ToInt16: Nat4$MachineNew -> Int16$MachineNew;
    -- Nat8ToInt16
    Nat8ToInt16: Nat8$MachineNew -> Int16$MachineNew;
    -- Convert16
    Convert16__IntToNatSat: Int16$MachineNew -> Nat16$MachineNew;
    Convert16__NatToIntSat: Nat16$MachineNew -> Int16$MachineNew;
    -- Convert32
    Convert32__SignExtend1: Bits1$MachineNew -> Bits32$MachineNew;
    Convert32__SignExtend2: Bits2$MachineNew -> Bits32$MachineNew;
    Convert32__SignExtend4: Bits4$MachineNew -> Bits32$MachineNew;
    Convert32__SignExtend8: Bits8$MachineNew -> Bits32$MachineNew;
    Convert32__SignExtend16: Bits16$MachineNew -> Bits32$MachineNew;
    Convert32__ZeroExtend1: Bits1$MachineNew -> Bits32$MachineNew;
    Convert32__ZeroExtend2: Bits2$MachineNew -> Bits32$MachineNew;
    Convert32__ZeroExtend4: Bits4$MachineNew -> Bits32$MachineNew;
    Convert32__ZeroExtend8: Bits8$MachineNew -> Bits32$MachineNew;
    Convert32__ZeroExtend16: Bits16$MachineNew -> Bits32$MachineNew;
    -- Bits64
    Bits64__Trunc32: Bits64$MachineNew -> Bits32$MachineNew;
    -- Bits128
    Bits128__Trunc32: Bits128$MachineNew -> Bits32$MachineNew;
    -- Int1ToInt32
    Int1ToInt32: Int1$MachineNew -> Int32$MachineNew;
    -- Int2ToInt32
    Int2ToInt32: Int2$MachineNew -> Int32$MachineNew;
    -- Int4ToInt32
    Int4ToInt32: Int4$MachineNew -> Int32$MachineNew;
    -- Int8ToInt32
    Int8ToInt32: Int8$MachineNew -> Int32$MachineNew;
    -- Int16ToInt32
    Int16ToInt32: Int16$MachineNew -> Int32$MachineNew;
    -- Nat1ToNat32
    Nat1ToNat32: Nat1$MachineNew -> Nat32$MachineNew;
    -- Nat2ToNat32
    Nat2ToNat32: Nat2$MachineNew -> Nat32$MachineNew;
    -- Nat4ToNat32
    Nat4ToNat32: Nat4$MachineNew -> Nat32$MachineNew;
    -- Nat8ToNat32
    Nat8ToNat32: Nat8$MachineNew -> Nat32$MachineNew;
    -- Nat16ToNat32
    Nat16ToNat32: Nat16$MachineNew -> Nat32$MachineNew;
    -- Nat1ToInt32
    Nat1ToInt32: Nat1$MachineNew -> Int32$MachineNew;
    -- Nat2ToInt32
    Nat2ToInt32: Nat2$MachineNew -> Int32$MachineNew;
    -- Nat4ToInt32
    Nat4ToInt32: Nat4$MachineNew -> Int32$MachineNew;
    -- Nat8ToInt32
    Nat8ToInt32: Nat8$MachineNew -> Int32$MachineNew;
    -- Nat16ToInt32
    Nat16ToInt32: Nat16$MachineNew -> Int32$MachineNew;
    -- Int16ToFlo32
    Int16ToFlo32: Int16$MachineNew -> Flo32$MachineNew;
    -- Nat16ToFlo32
    Nat16ToFlo32: Nat16$MachineNew -> Flo32$MachineNew;
    -- Int32ToFlo32
    Int32ToFlo32: Int32$MachineNew -> Flo32$MachineNew;
    -- Nat32ToFlo32
    Nat32ToFlo32: Nat32$MachineNew -> Flo32$MachineNew;
    -- Int64ToFlo32
    Int64ToFlo32: Int64$MachineNew -> Flo32$MachineNew;
    -- Nat64ToFlo32
    Nat64ToFlo32: Nat64$MachineNew -> Flo32$MachineNew;
    -- Int128ToFlo32
    Int128ToFlo32: Int128$MachineNew -> Flo32$MachineNew;
    -- Nat128ToFlo32
    Nat128ToFlo32: Nat128$MachineNew -> Flo32$MachineNew;
    -- Convert32
    Convert32__IntToNatSat: Int32$MachineNew -> Nat32$MachineNew;
    Convert32__NatToIntSat: Nat32$MachineNew -> Int32$MachineNew;
    -- Nat128ToFlo32Sat
    Nat128ToFlo32Sat: Nat128$MachineNew -> Flo32$MachineNew;
    -- Int32ToFlo32Rnd
    Int32ToFlo32Rnd: (Int32$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Nat32ToFlo32Rnd
    Nat32ToFlo32Rnd: (Nat32$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Int64ToFlo32Rnd
    Int64ToFlo32Rnd: (Int64$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Nat64ToFlo32Rnd
    Nat64ToFlo32Rnd: (Nat64$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Int128ToFlo32Rnd
    Int128ToFlo32Rnd: (Int128$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Nat128ToFlo32Rnd
    Nat128ToFlo32Rnd: (Nat128$MachineNew, IntW$MachineNew) -> Flo32$MachineNew;
    -- Convert64
    Convert64__SignExtend1: Bits1$MachineNew -> Bits64$MachineNew;
    Convert64__SignExtend2: Bits2$MachineNew -> Bits64$MachineNew;
    Convert64__SignExtend4: Bits4$MachineNew -> Bits64$MachineNew;
    Convert64__SignExtend8: Bits8$MachineNew -> Bits64$MachineNew;
    Convert64__SignExtend16: Bits16$MachineNew -> Bits64$MachineNew;
    Convert64__SignExtend32: Bits32$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend1: Bits1$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend2: Bits2$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend4: Bits4$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend8: Bits8$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend16: Bits16$MachineNew -> Bits64$MachineNew;
    Convert64__ZeroExtend32: Bits32$MachineNew -> Bits64$MachineNew;
    -- Bits128
    Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew;
    -- Int1ToInt64
    Int1ToInt64: Int1$MachineNew -> Int64$MachineNew;
    -- Int2ToInt64
    Int2ToInt64: Int2$MachineNew -> Int64$MachineNew;
    -- Int4ToInt64
    Int4ToInt64: Int4$MachineNew -> Int64$MachineNew;
    -- Int8ToInt64
    Int8ToInt64: Int8$MachineNew -> Int64$MachineNew;
    -- Int16ToInt64
    Int16ToInt64: Int16$MachineNew -> Int64$MachineNew;
    -- Int32ToInt64
    Int32ToInt64: Int32$MachineNew -> Int64$MachineNew;
    -- Nat1ToNat64
    Nat1ToNat64: Nat1$MachineNew -> Nat64$MachineNew;
    -- Nat2ToNat64
    Nat2ToNat64: Nat2$MachineNew -> Nat64$MachineNew;
    -- Nat4ToNat64
    Nat4ToNat64: Nat4$MachineNew -> Nat64$MachineNew;
    -- Nat8ToNat64
    Nat8ToNat64: Nat8$MachineNew -> Nat64$MachineNew;
    -- Nat16ToNat64
    Nat16ToNat64: Nat16$MachineNew -> Nat64$MachineNew;
    -- Nat32ToNat64
    Nat32ToNat64: Nat32$MachineNew -> Nat64$MachineNew;
    -- Nat1ToInt64
    Nat1ToInt64: Nat1$MachineNew -> Int64$MachineNew;
    -- Nat2ToInt64
    Nat2ToInt64: Nat2$MachineNew -> Int64$MachineNew;
    -- Nat4ToInt64
    Nat4ToInt64: Nat4$MachineNew -> Int64$MachineNew;
    -- Nat8ToInt64
    Nat8ToInt64: Nat8$MachineNew -> Int64$MachineNew;
    -- Nat16ToInt64
    Nat16ToInt64: Nat16$MachineNew -> Int64$MachineNew;
    -- Nat32ToInt64
    Nat32ToInt64: Nat32$MachineNew -> Int64$MachineNew;
    -- Int16ToFlo64
    Int16ToFlo64: Int16$MachineNew -> Flo64$MachineNew;
    -- Nat16ToFlo64
    Nat16ToFlo64: Nat16$MachineNew -> Flo64$MachineNew;
    -- Int32ToFlo64
    Int32ToFlo64: Int32$MachineNew -> Flo64$MachineNew;
    -- Nat32ToFlo64
    Nat32ToFlo64: Nat32$MachineNew -> Flo64$MachineNew;
    -- Int64ToFlo64
    Int64ToFlo64: Int64$MachineNew -> Flo64$MachineNew;
    -- Nat64ToFlo64
    Nat64ToFlo64: Nat64$MachineNew -> Flo64$MachineNew;
    -- Int128ToFlo64
    Int128ToFlo64: Int128$MachineNew -> Flo64$MachineNew;
    -- Nat128ToFlo64
    Nat128ToFlo64: Nat128$MachineNew -> Flo64$MachineNew;
    -- Convert64
    Convert64__IntToNatSat: Int64$MachineNew -> Nat64$MachineNew;
    Convert64__NatToIntSat: Nat64$MachineNew -> Int64$MachineNew;
    -- Int64ToFlo64Rnd
    Int64ToFlo64Rnd: (Int64$MachineNew, IntW$MachineNew) -> Flo64$MachineNew;
    -- Nat64ToFlo64Rnd
    Nat64ToFlo64Rnd: (Nat64$MachineNew, IntW$MachineNew) -> Flo64$MachineNew;
    -- Int128ToFlo64Rnd
    Int128ToFlo64Rnd: (Int128$MachineNew, IntW$MachineNew) -> Flo64$MachineNew;
    -- Nat128ToFlo64Rnd
    Nat128ToFlo64Rnd: (Nat128$MachineNew, IntW$MachineNew) -> Flo64$MachineNew;
    -- Convert128
    Convert128__SignExtend1: Bits1$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend2: Bits2$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend4: Bits4$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend8: Bits8$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend16: Bits16$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend32: Bits32$MachineNew -> Bits128$MachineNew;
    Convert128__SignExtend64: Bits64$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend1: Bits1$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend2: Bits2$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend4: Bits4$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend8: Bits8$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend16: Bits16$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend32: Bits32$MachineNew -> Bits128$MachineNew;
    Convert128__ZeroExtend64: Bits64$MachineNew -> Bits128$MachineNew;
    -- Int1ToInt128
    Int1ToInt128: Int1$MachineNew -> Int128$MachineNew;
    -- Int2ToInt128
    Int2ToInt128: Int2$MachineNew -> Int128$MachineNew;
    -- Int4ToInt128
    Int4ToInt128: Int4$MachineNew -> Int128$MachineNew;
    -- Int8ToInt128
    Int8ToInt128: Int8$MachineNew -> Int128$MachineNew;
    -- Int16ToInt128
    Int16ToInt128: Int16$MachineNew -> Int128$MachineNew;
    -- Int32ToInt128
    Int32ToInt128: Int32$MachineNew -> Int128$MachineNew;
    -- Int64ToInt128
    Int64ToInt128: Int64$MachineNew -> Int128$MachineNew;
    -- Nat1ToNat128
    Nat1ToNat128: Nat1$MachineNew -> Nat128$MachineNew;
    -- Nat2ToNat128
    Nat2ToNat128: Nat2$MachineNew -> Nat128$MachineNew;
    -- Nat4ToNat128
    Nat4ToNat128: Nat4$MachineNew -> Nat128$MachineNew;
    -- Nat8ToNat128
    Nat8ToNat128: Nat8$MachineNew -> Nat128$MachineNew;
    -- Nat16ToNat128
    Nat16ToNat128: Nat16$MachineNew -> Nat128$MachineNew;
    -- Nat32ToNat128
    Nat32ToNat128: Nat32$MachineNew -> Nat128$MachineNew;
    -- Nat64ToNat128
    Nat64ToNat128: Nat64$MachineNew -> Nat128$MachineNew;
    -- Nat1ToInt128
    Nat1ToInt128: Nat1$MachineNew -> Int128$MachineNew;
    -- Nat2ToInt128
    Nat2ToInt128: Nat2$MachineNew -> Int128$MachineNew;
    -- Nat4ToInt128
    Nat4ToInt128: Nat4$MachineNew -> Int128$MachineNew;
    -- Nat8ToInt128
    Nat8ToInt128: Nat8$MachineNew -> Int128$MachineNew;
    -- Nat16ToInt128
    Nat16ToInt128: Nat16$MachineNew -> Int128$MachineNew;
    -- Nat32ToInt128
    Nat32ToInt128: Nat32$MachineNew -> Int128$MachineNew;
    -- Nat64ToInt128
    Nat64ToInt128: Nat64$MachineNew -> Int128$MachineNew;
    -- Int32ToFlo128
    Int32ToFlo128: Int32$MachineNew -> Flo128$MachineNew;
    -- Nat32ToFlo128
    Nat32ToFlo128: Nat32$MachineNew -> Flo128$MachineNew;
    -- Int64ToFlo128
    Int64ToFlo128: Int64$MachineNew -> Flo128$MachineNew;
    -- Nat64ToFlo128
    Nat64ToFlo128: Nat64$MachineNew -> Flo128$MachineNew;
    -- Int128ToFlo128
    Int128ToFlo128: Int128$MachineNew -> Flo128$MachineNew;
    -- Nat128ToFlo128
    Nat128ToFlo128: Nat128$MachineNew -> Flo128$MachineNew;
    -- Int16ToFlo128
    Int16ToFlo128: Int16$MachineNew -> Flo128$MachineNew;
    -- Nat16ToFlo128
    Nat16ToFlo128: Nat16$MachineNew -> Flo128$MachineNew;
    -- Convert128
    Convert128__IntToNatSat: Int128$MachineNew -> Nat128$MachineNew;
    Convert128__NatToIntSat: Nat128$MachineNew -> Int128$MachineNew;
    -- IntW
    IntW__Add: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Sub: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Mul: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Div: (IntW$MachineNew, IntW$MachineNew) -> (IntW$MachineNew, IntW$MachineNew);
    IntW__Neg: IntW$MachineNew -> IntW$MachineNew;
    IntW__Abs: IntW$MachineNew -> IntW$MachineNew;
    IntW__Min: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Max: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Quo: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Rem: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Mod: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__Cmp: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__EQ: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__NE: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__LT: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__LE: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__GT: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__GE: (IntW$MachineNew, IntW$MachineNew) -> Bits1$MachineNew;
    IntW__IsZero: IntW$MachineNew -> Bits1$MachineNew;
    IntW__IsNeg: IntW$MachineNew -> Bits1$MachineNew;
    IntW__IsPos: IntW$MachineNew -> Bits1$MachineNew;
    IntW__Mul2n: (IntW$MachineNew, Nat64$MachineNew) -> IntW$MachineNew;
    IntW__Quo2n: (IntW$MachineNew, Nat64$MachineNew) -> IntW$MachineNew;
    IntW__MinVal: () -> IntW$MachineNew;
    IntW__MaxVal: () -> IntW$MachineNew;
    IntW__Zero: () -> IntW$MachineNew;
    IntW__One: () -> IntW$MachineNew;
    IntW__AddSat: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__SubSat: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__MulSat: (IntW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    IntW__NegSat: IntW$MachineNew -> IntW$MachineNew;
    IntW__AbsSat: IntW$MachineNew -> IntW$MachineNew;
    IntW__AddChk: (IntW$MachineNew, IntW$MachineNew) -> (IntW$MachineNew, Bits1$MachineNew);
    IntW__SubChk: (IntW$MachineNew, IntW$MachineNew) -> (IntW$MachineNew, Bits1$MachineNew);
    IntW__MulChk: (IntW$MachineNew, IntW$MachineNew) -> (IntW$MachineNew, Bits1$MachineNew);
    IntW__NegChk: IntW$MachineNew -> (IntW$MachineNew, Bits1$MachineNew);
    IntW__AbsChk: IntW$MachineNew -> (IntW$MachineNew, Bits1$MachineNew);
    -- NatW
    NatW__Add: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Sub: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Mul: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Div: (NatW$MachineNew, NatW$MachineNew) -> (NatW$MachineNew, NatW$MachineNew);
    NatW__Min: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Max: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Quo: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Rem: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Mod: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__Cmp: (NatW$MachineNew, NatW$MachineNew) -> IntW$MachineNew;
    NatW__EQ: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__NE: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__LT: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__LE: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__GT: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__GE: (NatW$MachineNew, NatW$MachineNew) -> Bits1$MachineNew;
    NatW__IsZero: NatW$MachineNew -> Bits1$MachineNew;
    NatW__Mul2n: (NatW$MachineNew, Nat64$MachineNew) -> NatW$MachineNew;
    NatW__Quo2n: (NatW$MachineNew, Nat64$MachineNew) -> NatW$MachineNew;
    NatW__MinVal: () -> NatW$MachineNew;
    NatW__MaxVal: () -> NatW$MachineNew;
    NatW__Zero: () -> NatW$MachineNew;
    NatW__One: () -> NatW$MachineNew;
    NatW__AddSat: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__SubSat: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__MulSat: (NatW$MachineNew, NatW$MachineNew) -> NatW$MachineNew;
    NatW__AddChk: (NatW$MachineNew, NatW$MachineNew) -> (NatW$MachineNew, Bits1$MachineNew);
    NatW__SubChk: (NatW$MachineNew, NatW$MachineNew) -> (NatW$MachineNew, Bits1$MachineNew);
    NatW__MulChk: (NatW$MachineNew, NatW$MachineNew) -> (NatW$MachineNew, Bits1$MachineNew);
    -- FloW
    FloW__Add: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Sub: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Mul: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Div: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Neg: FloW$MachineNew -> FloW$MachineNew;
    FloW__Abs: FloW$MachineNew -> FloW$MachineNew;
    FloW__MulAdd: (FloW$MachineNew, FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Sqrt: FloW$MachineNew -> FloW$MachineNew;
    FloW__Min: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Max: (FloW$MachineNew, FloW$MachineNew) -> FloW$MachineNew;
    FloW__Classify: FloW$MachineNew -> IntW$MachineNew;
    FloW__Cmp: (FloW$MachineNew, FloW$MachineNew) -> IntW$MachineNew;
    FloW__EQ: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__NE: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__LT: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__LE: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__GT: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__GE: (FloW$MachineNew, FloW$MachineNew) -> Bits1$MachineNew;
    FloW__MinVal: () -> FloW$MachineNew;
    FloW__IsFinite: FloW$MachineNew -> Bits1$MachineNew;
    FloW__IsInf: FloW$MachineNew -> Bits1$MachineNew;
    FloW__IsNaN: FloW$MachineNew -> Bits1$MachineNew;
    FloW__SignBit: FloW$MachineNew -> Bits1$MachineNew;
    FloW__BitcastBits64: FloW$MachineNew -> Bits64$MachineNew;
    -- Target-dependent numerical conversions; rounding operands retain the ABI bridge.
    Int32ToFloW: Int32$MachineNew -> FloW$MachineNew;
    IntWToFloW: IntW$MachineNew -> FloW$MachineNew;
    NatWToFloW: NatW$MachineNew -> FloW$MachineNew;
    FloWToIntW: FloW$MachineNew -> IntW$MachineNew;
    FloWToNatW: FloW$MachineNew -> NatW$MachineNew;
    FloWToIntWSat: FloW$MachineNew -> IntW$MachineNew;
    FloWToNatWSat: FloW$MachineNew -> NatW$MachineNew;
    FloWToIntWChk: FloW$MachineNew -> (IntW$MachineNew, Bits1$MachineNew);
    FloWToIntWRnd: (FloW$MachineNew, IntW$MachineNew) -> IntW$MachineNew;
    FloWToNatWRnd: (FloW$MachineNew, IntW$MachineNew) -> NatW$MachineNew;
    IntWToFloWRnd: (IntW$MachineNew, IntW$MachineNew) -> FloW$MachineNew;
    NatWToFloWRnd: (NatW$MachineNew, IntW$MachineNew) -> FloW$MachineNew;
    -- BoolFalse
    BoolFalse: () -> Bool$MachineNew;
    -- BoolTrue
    BoolTrue: () -> Bool$MachineNew;
    -- BoolNot
    BoolNot: Bool$MachineNew -> Bool$MachineNew;
    -- BoolAnd
    BoolAnd: (Bool$MachineNew, Bool$MachineNew) -> Bool$MachineNew;
    -- BoolOr
    BoolOr: (Bool$MachineNew, Bool$MachineNew) -> Bool$MachineNew;
    -- BoolEQ
    BoolEQ: (Bool$MachineNew, Bool$MachineNew) -> Bool$MachineNew;
    -- BoolNE
    BoolNE: (Bool$MachineNew, Bool$MachineNew) -> Bool$MachineNew;
}

-- Typed Boxes and managed references. Pair is an identity-bearing managed
-- pair of two Boxes; it is not independent multiple-result transport.
-- Bounded box32/box64 constructors retain their stated range preconditions.
define MachineNewReferenceOperations: Category == with {
    -- Signed target-word two's-complement bits at the representation boundary.
    -- TryBoxIData returns (immediate, true) or (zero Box, false); never allocates.
    -- UnboxIData rejects every other tag; generic Int64 cells are not IData.
    TryBoxIData: Word$MachineNew -> (Box$MachineNew, Bool$MachineNew);
    UnboxIData: Box$MachineNew -> Word$MachineNew;
    IsBoxIData: Box$MachineNew -> Bool$MachineNew;
    BoxBits32: Bits32$MachineNew -> Box$MachineNew;
    BoxInt32: Int32$MachineNew -> Box$MachineNew;
    BoxFlo32: Flo32$MachineNew -> Box$MachineNew;
    BoxBits128: Bits128$MachineNew -> Box$MachineNew;
    BoxRec: Rec$MachineNew -> Box$MachineNew;
    UnboxBits32: Box$MachineNew -> Bits32$MachineNew;
    UnboxInt32: Box$MachineNew -> Int32$MachineNew;
    UnboxFlo32: Box$MachineNew -> Flo32$MachineNew;
    UnboxBits128: Box$MachineNew -> Bits128$MachineNew;
    UnboxRec: Box$MachineNew -> Rec$MachineNew;
    IsBoxBits32: Box$MachineNew -> Bool$MachineNew;
    IsBoxInt32: Box$MachineNew -> Bool$MachineNew;
    IsBoxFlo32: Box$MachineNew -> Bool$MachineNew;
    IsBoxBits128: Box$MachineNew -> Bool$MachineNew;
    IsBoxRec: Box$MachineNew -> Bool$MachineNew;
    BoxBits64: Bits64$MachineNew -> Box$MachineNew;
    BoxInt64: Int64$MachineNew -> Box$MachineNew;
    BoxNat64: Nat64$MachineNew -> Box$MachineNew;
    BoxFlo64: Flo64$MachineNew -> Box$MachineNew;
    UnboxBits64: Box$MachineNew -> Bits64$MachineNew;
    UnboxInt64: Box$MachineNew -> Int64$MachineNew;
    UnboxNat64: Box$MachineNew -> Nat64$MachineNew;
    UnboxFlo64: Box$MachineNew -> Flo64$MachineNew;
    IsBoxBits64: Box$MachineNew -> Bool$MachineNew;
    IsBoxInt64: Box$MachineNew -> Bool$MachineNew;
    IsBoxNat64: Box$MachineNew -> Bool$MachineNew;
    IsBoxFlo64: Box$MachineNew -> Bool$MachineNew;
    Box32Bits64: Bits64$MachineNew -> Box$MachineNew;
    Box32Int64: Int64$MachineNew -> Box$MachineNew;
    Box32Nat64: Nat64$MachineNew -> Box$MachineNew;
    Box32Bits128: Bits128$MachineNew -> Box$MachineNew;
    Box64Bits128: Bits128$MachineNew -> Box$MachineNew;
    Pair__New: (Box$MachineNew, Box$MachineNew) -> Pair$MachineNew;
    Pair__Car: Pair$MachineNew -> Box$MachineNew;
    Pair__Cdr: Pair$MachineNew -> Box$MachineNew;
    Pair__SetCar: (Pair$MachineNew, Box$MachineNew) -> ();
    Pair__SetCdr: (Pair$MachineNew, Box$MachineNew) -> ();
    BoxPair: Pair$MachineNew -> Box$MachineNew;
    UnboxPair: Box$MachineNew -> Pair$MachineNew;
    IsBoxPair: Box$MachineNew -> Bool$MachineNew;
    BoxArr: Arr$MachineNew -> Box$MachineNew;
    UnboxArr: Box$MachineNew -> Arr$MachineNew;
    IsBoxArr: Box$MachineNew -> Bool$MachineNew;
    BoxHet: Het$MachineNew -> Box$MachineNew;
    UnboxHet: Box$MachineNew -> Het$MachineNew;
    IsBoxHet: Box$MachineNew -> Bool$MachineNew;
    BoxGar: Gar$MachineNew -> Box$MachineNew;
    UnboxGar: Box$MachineNew -> Gar$MachineNew;
    IsBoxGar: Box$MachineNew -> Bool$MachineNew;
}

-- Structural operations. Type operands and Het field indices/counts are static.
-- Arr/Gar tails are uninitialized. Extents/indices must be valid and in range;
-- access has the same unchecked contract as the underlying FOAM instructions.
-- Extents must also fit the target runtime signed extent ABI. Gar H/T can be
-- a primitive or a static Cross of primitives, with the existing TR alignment.
define MachineNewArrOperations: Category == with {
    Arr__New: (T: Type, n: NatW$MachineNew) -> Arr$MachineNew;
    Arr__Elt: (T: Type, a: Arr$MachineNew, i: NatW$MachineNew) -> T;
    Arr__Set: (T: Type, a: Arr$MachineNew, i: NatW$MachineNew, x: T) -> T;
    Arr__Dispose: Arr$MachineNew -> ();
}
define MachineNewHetOperations: Category == with {
    Het__Fmt: Tuple(NatW$MachineNew) -> Word$MachineNew;
    Het__New: (Word$MachineNew, NatW$MachineNew) -> Het$MachineNew;
    Het__Elt: (T: Type, a: Het$MachineNew, fmt: Word$MachineNew, i: NatW$MachineNew) -> T;
    Het__Set: (T: Type, a: Het$MachineNew, fmt: Word$MachineNew, i: NatW$MachineNew, x: T) -> T;
}
define MachineNewGarOperations: Category == with {
    Gar__New: (H: Type, T: Type, n: NatW$MachineNew, h: H) -> Gar$MachineNew;
    Gar__Header: (H: Type, T: Type, a: Gar$MachineNew) -> H;
    Gar__SetHeader: (H: Type, T: Type, a: Gar$MachineNew, h: H) -> H;
    Gar__Elt: (H: Type, T: Type, a: Gar$MachineNew, i: NatW$MachineNew) -> T;
    Gar__Set: (H: Type, T: Type, a: Gar$MachineNew, i: NatW$MachineNew, x: T) -> T;
}

-- Backend/link queries are symbolic in backend-neutral AO. GMP is true only
-- for an explicitly linked native provider. BDW describes the compiled collector.
define MachineNewHostOperations: Category == with {
    Host__Environment: () -> Bits8$MachineNew;
    Host__HasNativeIntegers: () -> Bool$MachineNew;
    Host__HasGmpProvider: () -> Bool$MachineNew;
    Host__UsesBdwGc: () -> Bool$MachineNew;
}

---- math-types.as: Foundational operation categories. These do not select a
---- value representation.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Foundational operation categories. These do not select a value representation.
-- DataType clients use `T: DataType with CategoryName`; ordinary Type clients
-- may use the same categories. Bool currently retains Boolean's bootstrap identity.
#include "axllib"
#library FoundationNames "foundation-names.ao"
import from FoundationNames;
#library NativeCounts "fixed-integer.ao"
import from NativeCounts;
macro Nat == SNat;

+++ Equality according to the documented semantics of the domain.
+++ This signature alone does not assert reflexivity for IEEE NaNs.
define Equality: Category == with {
    +++ Test domain equality; IEEE numerical equality need not be reflexive for NaN.
    =: (x: %, y: %) -> Bool;
    +++ Negate domain equality, including IEEE unordered numerical equality.
    ~=: (x: %, y: %) -> Bool;
}

+++ Comparison predicates. Total ordering is a stronger provider contract.
+++ IEEE unordered comparisons are all false; ~= is still true for NaN.
define Comparison: Category == Equality with {
    <: (x: %, y: %) -> Bool;
    <=: (x: %, y: %) -> Bool;
    >: (x: %, y: %) -> Bool;
    >=: (x: %, y: %) -> Bool;
}

+++ Parenthesized elementary arithmetic, without ring or field axioms.
+++ The provider specifies overflow, rounding and representability preconditions.
+++ Fixed-width wraparound and floating arithmetic are not exact Integer laws.
+++ Constants and literal interpretation are separate capabilities below.
define Arithmetic: Category == with {
    +: (x: %, y: %) -> %;
    -: (x: %, y: %) -> %;
    *: (x: %, y: %) -> %;
}

+++ Checked elementary arithmetic; inspect value only when valid? is true.
+++ False reports that the exact mathematical result is unrepresentable.
define CheckedArithmetic: Category == Arithmetic with {
    checkedAdd: (x: %, y: %) -> (value: %, valid?: Bool);
    checkedSub: (x: %, y: %) -> (value: %, valid?: Bool);
    checkedMul: (x: %, y: %) -> (value: %, valid?: Bool);
}

+++ Integral arithmetic with total numerical comparison on its values.
+++ For valid division x=q*y+r, abs(r)<abs(y); r follows the dividend's sign.
+++ Require y~=0. quo/divide also require a representable quotient.
+++ rem and mod do not require a representable quotient: MIN rem -1 is zero.
+++ mod returns a value in [0,abs(y)), even when y is negative.
+++ Natural subtraction requires x>=y; overflow policy belongs to the provider.
define IntegralType: Category == Join(Arithmetic, Comparison) with {
    zero?: (x: %) -> Bool;
    one?: (x: %) -> Bool;
    quo: (x: %, y: %) -> %;
    rem: (x: %, y: %) -> %;
    mod: (x: %, y: %) -> %;
    divide: (x: %, y: %) -> (quotient: %, remainder: %);
}

+++ Signed integral values. Negation/abs require representability when bounded;
+++ a wrapping provider documents its result outside that mathematical subset.
+++ Ordering is not claimed compatible with additions which overflow.
define IntegerType: Category == IntegralType with {
    -: (x: %) -> %;
    abs: (x: %) -> %;
    negative?: (x: %) -> Bool;
    positive?: (x: %) -> Bool;
}

+++ Nonnegative integral values; this is not a ring category.
+++ Subtraction's mathematical contract requires x>=y.
define NaturalType: Category == IntegralType with {}

+++ Floating arithmetic and IEEE classification, without exact field axioms.
+++ Comparisons with NaN are unordered; +0 and -0 compare equal.
+++ signBit? distinguishes their representations. Rounding/exceptions are
+++ specified by the concrete format and primitive operations.
define FloatingPointType: Category == Join(Arithmetic, Comparison) with {
    /: (x: %, y: %) -> %;
    -: (x: %) -> %;
    abs: (x: %) -> %;
    zero?: (x: %) -> Bool;
    finite?: (x: %) -> Bool;
    infinite?: (x: %) -> Bool;
    nan?: (x: %) -> Bool;
    signBit?: (x: %) -> Bool;
    negative?: (x: %) -> Bool;
}

+++ Bitstring equality and Boolean operations, distinct from Natural arithmetic.
+++ Binary operations require equal lengths and preserve that length.
+++ Bit zero is the least significant bit; bit? requires i<length(x).
+++ Shifts are logical, preserve length, and return zero for n>=length(x).
+++ Rotations reduce n modulo length; empty bitstrings remain empty.
+++ Leading zero bits are significant. Concatenation is a separate capability.
+++ Nat is the current native mathematical domain, not a MachineNew carrier.
+++ Its later DataType migration must preserve the count-domain identity.
define BitStringType: Category == Equality with {
    length: (x: %) -> Nat;
    bit?: (x: %, i: Nat) -> Bool;
    ~: (x: %) -> %;
    /\: (x: %, y: %) -> %;
    \/: (x: %, y: %) -> %;
    xor: (x: %, y: %) -> %;
    shiftLeft: (x: %, n: Nat) -> %;
    shiftRight: (x: %, n: Nat) -> %;
    rotateLeft: (x: %, n: Nat) -> %;
    rotateRight: (x: %, n: Nat) -> %;
}

+++ Numeric zero/one exports, independent of text or literal parsing.
+++ Complete public numeric domains retain this notation. The current compiler
+++ cannot publish these non-Word scalar DataType values; capability profiles
+++ using constructor functions are diagnostic and do not replace this API.
define ScalarConstants: Category == with {
    0: %;
    1: %;
}

+++ Representable range, or finite numerical range for a floating provider.
+++ This does not impose total ordering on floating infinities and NaNs.
define BoundedType: Category == with {
    min: %;
    max: %;
}

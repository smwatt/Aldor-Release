---- scalar-memberships.as: Mathematical membership layer over accepted
---- ordinary native values.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Mathematical membership layer over accepted ordinary native values.
-- Reuse existing exports and representation; no arithmetic wrappers or text.
#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
#library FixedInteger "fixed-integer.ao"
import from FoundationNames,MathTypes,FixedInteger;
extend SInt: IntegerType == SInt add {};
extend SNat: NaturalType == SNat add {};
extend Int: IntegerType == Int add {};
extend Nat: NaturalType == Nat add {};
-- Fixed packed-map domains cannot claim these ordinary-map signatures.
-- Their intrinsic DataType replacement remains the opt-in foundation profile.

---- aldormath.as: Public AldorMath imports and mathematical domain names.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- AldorMath extends AldorStd; the dependency never points in the other direction.
#assert AldorMathPublic
#include "aldormath-internal"
#unassert AldorMathPublic
#library AldorMath "aldormath"
import from AldorMath;
inline from AldorMath;
-- Select the mathematical extension view of the existing nominal domains.
macro Integer == NewInteger$AldorMath;
macro Natural == NewNatural$AldorMath;
-- Module is precisely the left-module category, including its identity.
-- An inferred global category-mapping alias currently loses this proof in AO.
macro Module == LeftModule$AldorMath;
-- Retain bootstrap I/O values without importing its historical algebra.
import { TextWriter: Type; } from AxlLib;
import { print: %; } from TextWriter;
import { <<: (TextWriter, %) -> TextWriter; } from String;
import { newline: %; <<: (TextWriter, %) -> TextWriter; } from Char;

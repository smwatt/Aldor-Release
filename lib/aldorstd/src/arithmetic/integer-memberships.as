---- integer-memberships.as: Category membership belongs to this later layer,
---- not to the representation.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Category membership belongs to this later layer, not to the representation.
#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
#library IntegerValues "new-integer.ao"
import from FoundationNames,MathTypes,IntegerValues;

extend NewInteger: IntegerType == NewInteger add {};
extend NewNatural: NaturalType == NewNatural add {};

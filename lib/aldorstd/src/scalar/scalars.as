---- scalars.as: Include after axllib. Imports the compiler's packed raw/box
---- protocol and.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Include after axllib. Imports the compiler's packed raw/box protocol and
-- the library domains, without changing their nominal primitive identities.
-- Supported here: Int/Nat16/32/64, SInt/SNat, Float16. Float32/64 definitions
-- remain available only for the preserved compiler diagnostics; see STATUS.md.
#library ScalarSupport "scalar-support.ao"
#library FixedInteger "fixed-integer.ao"
import from ScalarSupport, FixedInteger;
#library FixedFloat "fixed-float.ao"
import from FixedFloat;

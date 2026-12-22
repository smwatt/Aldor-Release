---- scalar-names.as: Naming changes only. These are the accepted domains, not
---- new nominal types.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Naming changes only. These are the accepted domains, not new nominal types.
-- Their existing Type/Map/PackedMap representations have NOT been migrated.
#include "axllib"
#library FixedInteger "fixed-integer.ao"
#library FixedFloat "fixed-float.ao"
import from FixedInteger, FixedFloat;

-- Int/Nat are native domains in fixed-integer, with direct memberships.
+++ Fixed floating names. Existing support qualifications still apply.
Flo16 == Float16;
Flo32 == Float32;
Flo64 == Float64;
-- Flo is reserved for the native FloW implementation. Do not identify it with
-- a fixed-width or historical floating domain merely because widths coincide.

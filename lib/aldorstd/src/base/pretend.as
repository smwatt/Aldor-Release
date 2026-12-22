---- pretend.as: Explicit operational approximations of category laws.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "axllib"

-- Explicitly records false mathematical laws; it does not make them true.
-- Runtime has on anonymous/compound category arguments retains an inherited
-- compiler limitation; see test/referrals/category-runtime/.
define Pretend(C: Category): Category
== C with {
    lie: String;
        ++: Describes the exact laws this operational approximation violates.
}

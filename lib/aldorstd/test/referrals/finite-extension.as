---- foundation-memberships.as: Established finite and order memberships.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

extend Boolean: Join(TotallyOrderedType, FiniteType)
== add {
    cardinality: Natural == 2;
    generator(): Generator % == generate {
        yield false;
        yield true;
    }
}

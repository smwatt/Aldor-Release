---- packing-geometry.as: Exact private geometry for packed exponent vectors.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Included by its owning constructor. No public carrier/category is selected.
-- bitLength(d) = ceil(log2(d+1)), including d=0. The grade bound is n*d.
local packingGeometry(n: Natural, d: Natural, width: Nat): (Nat, Nat, Nat) == {
    import from Natural, Nat;
    local b: Nat := bitLength d;
    local g: Nat := bitLength(n*d);
    local required: Natural := n*coerce(b)$Natural + coerce(g)$Natural;
    required > coerce(width)$Natural =>
        error "Packed exponent: geometry exceeds carrier";
    (b,g,toNat(required)$Natural);
}

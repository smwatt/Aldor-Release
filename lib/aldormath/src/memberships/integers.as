---- integers.as: Mathematical memberships of the existing Std integers.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath-internal"
#library Algebra "algebra.ao"
import from Algebra;

extend Integer: Join(EuclideanDomain$Algebra, TotallyOrderedType$AldorStd)
== Integer add {
    normalize(x: %): (%, %) == {
        negative? x => (-1, -x);
        (1, x);
    }
    exactDivide(x: %, y: %): % == exactQuotient(x, y);
    gcdex(x: %, y: %): (%, %, %) == extendedGcd(x, y);
}

extend Natural: Join(Semiring$Algebra, CancellationAbelianMonoid$Algebra,
    TotallyOrderedType$AldorStd, Lattice$Algebra)
== Natural add {
    import from Partial %;
    (x: %) - (y: %): Partial % == {
        x < y => undefined;
        coerce((x - y)@%);
    }
    inf(x: %, y: %): % == min(x, y);
    sup(x: %, y: %): % == max(x, y);
}

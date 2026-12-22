---- complex-values.as: A central square root of minus one over a ring.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath-internal"
#library Algebra "algebra.ao"
import from Algebra;

define ComplexType(F: Ring): Category
== Ring with {
    complex: (F, F) -> %;
    coerce: F -> %;
    real: % -> F;
    imag: % -> F;
    conj: % -> %;
    norm: % -> F;
        ++: For $(a,b)$ returns $a*a+b*b$; multiplicativity requires
        ++  additional coefficient hypotheses.
    if F has (with { sqrt: % -> %; }) then abs: % -> F;
}

Complex(F: Ring): ComplexType F with {
    if F has CommutativeRing then CommutativeRing;
} == add {
    Rep == Record(re: F, im: F);
    import from Rep, F;

    complex(a: F, b: F): % == per [a, b];
    coerce(a: F): % == complex(a, 0);
    real(z: %): F == rep(z).re;
    imag(z: %): F == rep(z).im;
    0: % == complex(0, 0);
    1: % == complex(1, 0);
    (x: %) = (y: %): Bool == real x = real y and imag x = imag y;
    (x: %) + (y: %): % == complex(real x + real y, imag x + imag y);
    -(x: %): % == complex(-real x, -imag x);
    (x: %) - (y: %): % == complex(real x - real y, imag x - imag y);
    (x: %) * (y: %): % == complex(
        real x * real y - imag x * imag y,
        real x * imag y + imag x * real y);
    conj(z: %): % == complex(real z, -imag z);
    norm(z: %): F == real z * real z + imag z * imag z;
    if F has (with { sqrt: % -> %; }) then {
        abs(z: %): F == sqrt norm z;
    }
}

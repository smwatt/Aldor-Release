---- quotient-field.as: The fraction field of an integral domain.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath-internal"
#library Algebra "algebra.ao"
import from Algebra;

QuotientField(R: IntegralDomain): Field with {
    fraction: (R, R) -> %;
        ++: Constructs $a/b$; errors when $b=0$.
    coerce: R -> %;
    numerator: % -> R;
    denominator: % -> R;
} == add {
    Rep == Record(num: R, den: R);
    import from Rep, R;

    fraction(a: R, b: R): % == {
        zero? b => error "QuotientField: zero denominator";
        zero? a => per [0, 1];
        if R has GcdDomain then {
            g := gcd(a, b);
            a := exactDivide(a, g);
            b := exactDivide(b, g);
        }
        if R has ExactDivisionDomain then {
            (u, n) := normalize b;
            a := exactDivide(a, u);
            b := n;
        }
        per [a, b];
    }

    coerce(x: R): % == fraction(x, 1);
    numerator(x: %): R == rep(x).num;
    denominator(x: %): R == rep(x).den;
    0: % == per [0, 1];
    1: % == per [1, 1];
    zero?(x: %): Bool == zero? numerator x;

    (x: %) = (y: %): Bool ==
        numerator x * denominator y = numerator y * denominator x;
    (x: %) + (y: %): % == fraction(
        numerator x * denominator y + numerator y * denominator x,
        denominator x * denominator y);
    -(x: %): % == fraction(-numerator x, denominator x);
    (x: %) - (y: %): % == x + (-y);
    (x: %) * (y: %): % == fraction(
        numerator x * numerator y, denominator x * denominator y);
    inverse(x: %): % == {
        zero? x => error "QuotientField: inverse of zero";
        fraction(denominator x, numerator x);
    }
}

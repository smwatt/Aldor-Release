---- algebra.as: Conventional exact algebraic structures.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath-internal"

define AbelianMonoid: Category
== (EqualityType$AldorStd) with {
    0: %;
    +: (%, %) -> %;
    +: Tuple % -> %;
    zero?: % -> Bool;
    default {
        zero?(x: %): Bool == x = 0;
        (+)(xs: Tuple %): % == {
            import from SingleInteger, Tuple %;
            n := length xs;
            n = 0 => 0;
            s := element(xs, 1);
            for j in 2..n repeat s := s + element(xs, j);
            s;
        }
    }
}

define CancellationAbelianMonoid: Category
== AbelianMonoid with {
    -: (%, %) -> Partial %;
        ++: $b-a$ is the unique $c$ with $a+c=b$, when it exists.
}

define AbelianGroup: Category
== CancellationAbelianMonoid with {
    -: % -> %;
    -: (%, %) -> %;
    default {
        import from Partial %;
        (x: %) - (y: %): Partial % == coerce((x - y)@%);
    }
}

define Monoid: Category
== (EqualityType$AldorStd) with {
    1: %;
    *: (%, %) -> %;
    *: Tuple % -> %;
    ^: (%, Natural) -> %;
        ++: Natural powers; the zeroth power is1, including for a zero element.
    default {
        (x: %) ^ (n: Natural): % == {
            import from Natural;
            value: % := 1;
            while n > 0 repeat {
                if odd? n then value := value * x;
                n := n quo 2;
                if n > 0 then x := x * x;
            }
            value;
        }
        (*)(xs: Tuple %): % == {
            import from SingleInteger, Tuple %;
            n := length xs;
            n = 0 => 1;
            p := element(xs, 1);
            for j in 2..n repeat p := p * element(xs, j);
            p;
        }
    }
}

define Semiring: Category
== Join(AbelianMonoid, Monoid);
    ++: Multiplication distributes over addition on both sides; zero annihilates.

define Ring: Category
== Join(Semiring, AbelianGroup) with {
    normalize: % -> (unit: %, normal: %);
        ++: Returns $u,n$ with $u*n=x$ and $u$ a unit. Normalization is
        ++  idempotent with unit1 for a normal value; normalize(0)=(1,0).
    default {
        normalize(x: %): (%, %) == (1, x);
    }
}

define CommutativeRing: Category
== Ring with {};

define IntegralDomain: Category
== CommutativeRing with {};
    ++: A nonzero commutative ring without zero divisors.

define CanonicalUnitNormalType: Category
== Ring with {};
    ++: Normal components of all associates agree.

define ExactDivisionDomain: Category
== IntegralDomain with {
    exactDivide: (%, %) -> %;
        ++: Errors for zero denominator or nonexact division.
}

define GcdDomain: Category
== Join(ExactDivisionDomain, CanonicalUnitNormalType) with {
    gcd: (%, %) -> %;
    lcm: (%, %) -> %;
        ++: Canonical gcd/lcm; gcd(0,0)=0 and lcm(x,0)=0.
    default {
        lcm(x: %, y: %): % == {
            zero? x or zero? y => 0;
            (u, n) := normalize(exactDivide(x, gcd(x, y)) * y);
            n;
        }
    }
}

define UniqueFactorizationDomain: Category
== GcdDomain with {};
    ++: Asserts unique factorization; no factorization algorithm is required.

define PrincipalIdealDomain: Category
== UniqueFactorizationDomain with {};

define EuclideanDomain: Category
== PrincipalIdealDomain with {
    divide: (%, %) -> (%, %);
    quo: (%, %) -> %;
    rem: (%, %) -> %;
    gcdex: (a: %, b: %) -> (g: %, u: %, v: %);
        ++: $u*a+v*b=g$, with $g$ the normalized gcd.
}

define SkewField: Category
== Ring with {
    inverse: % -> %;
        ++: Two-sided multiplicative inverse; errors for zero.
}

define Field: Category
== Join(EuclideanDomain, SkewField) with {
    /: (%, %) -> %;
        ++: Errors for zero denominator.
    default {
        (x: %) / (y: %): % == x * inverse y;
        exactDivide(x: %, y: %): % == x / y;
        divide(x: %, y: %): (%, %) == (x / y, 0);
        (quo)(x: %, y: %): % == x / y;
        (rem)(x: %, y: %): % == { inverse y; 0 };
        normalize(x: %): (%, %) == {
            zero? x => (1, 0);
            (x, 1);
        }
        gcd(x: %, y: %): % == {
            zero? x and zero? y => 0;
            1;
        }
        gcdex(x: %, y: %): (%, %, %) == {
            not zero? x => (1, inverse x, 0);
            not zero? y => (1, 0, inverse y);
            (0, 0, 0);
        }
    }
}

define FiniteField: Category
== Join(Field, FiniteType$AldorStd) with {
    characteristic: Natural;
}

define Lattice: Category
== (EqualityType$AldorStd) with {
    inf: (%, %) -> %;
    sup: (%, %) -> %;
        ++: Meet/join satisfy absorption; distinct from any chosen total order.
}

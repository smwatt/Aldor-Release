---- algebraic-values.as: Immutable simple algebraic field extensions.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"
#library PolynomialTypes "polynomial-type.ao"
import from PolynomialTypes, Natural;
#include "../polynomials/polynomial-euclidean.as"

SimpleAlgebraicExtension(
    F: Field,
    P: UnivariatePolynomialType(F, Natural),
    p: P
): Field with {
    coerce: F -> %;
    coerce: P -> %;
    lift: % -> P;
        ++: Unique reduced representative, zero or of degree below degree(p).
    root: %;
        ++: The residue of the polynomial indeterminate.
    check!: () -> ();
        ++: Explicit irreducibility verification over finite fields; other
        ++  coefficient fields diagnose unsupported verification. Construction
        ++  assumes a nonconstant irreducible p, which need not be monic.
    if F has FiniteField then FiniteField;
} == add {
    Rep == P;
    import from Rep, F, Natural;

    if zero? p then error "SimpleAlgebraicExtension: zero defining polynomial";
    if degree p = 0 then error "SimpleAlgebraicExtension: constant defining polynomial";
    local n: Natural == degree p;
    local modulus: P == inverse(lcoeff p) * p;
    local division: (P, P) -> (P, P) == portableDivision(F, P);
    local commonGcd: (P, P) -> P == polynomialGcd(F, P, inverse$F, division);
    local commonGcdex: (P, P) -> (P, P, P) == polynomialGcdex(F, P, inverse$F, division);
    local reduce(a: P): P == { (q, r) := division(a, modulus); r; }
    local product(a: P, b: P): P == reduce(a * b);

    0: % == per(0@P);
    1: % == per(1@P);
    coerce(c: F): % == per(coerce(c)$P);
    coerce(a: P): % == per reduce a;
    lift(a: %): P == rep a;
    root: % == coerce(monom(1@F, 1@Natural)$P);
    zero?(a: %): Bool == zero?(rep a);
    (a: %) = (b: %): Bool == rep(a) = rep(b);
    (a: %) + (b: %): % == per(rep(a) + rep(b));
    -(a: %): % == per(-rep(a));
    (a: %) - (b: %): % == per(rep(a) - rep(b));
    (a: %) * (b: %): % == per product(rep a, rep b);
    inverse(a: %): % == {
        zero? a => error "SimpleAlgebraicExtension: inverse of zero";
        (g, u, v) := commonGcdex(rep a, modulus);
        g ~= 1@P => error "SimpleAlgebraicExtension: noninvertible element";
        coerce u;
    }

    check!(): () == {
        if F has FiniteField then {
            q: Natural := cardinality$F;
            x: P := reduce(monom(1@F, 1@Natural)$P);
            h: P := x;
            i: Natural := 1;
            -- A reducible degree-n polynomial has a factor of degree at most
            -- n/2. Frobenius powers detect every such factor, including repeats.
            while i <= n repeat {
                h := binaryPower(P, h, q, 1@P, product);
                if i <= n quo 2 and commonGcd(h - x, modulus) ~= 1@P then
                    error "SimpleAlgebraicExtension: reducible defining polynomial";
                i := i + 1;
            }
            if h ~= x then error "SimpleAlgebraicExtension: reducible defining polynomial";
        }
        else error "SimpleAlgebraicExtension: irreducibility check unsupported for this field";
    }

    if F has FiniteField then {
        characteristic: Natural == characteristic$F;
        cardinality: Natural == (cardinality$F)^n;
        local representatives(k: Natural): Generator P == generate {
            if k = 0 then yield(0@P);
            else {
                for lower in representatives(k - 1) repeat {
                    for c in (generator()$F) repeat
                        yield(lower + monom(c, k - 1)$P);
                }
            }
        }
        generator(): Generator % == generate {
            for value in representatives n repeat yield per value;
        }
    }
}

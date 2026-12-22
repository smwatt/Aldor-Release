---- prime-field.as: Prime fields with native and unrestricted modulus arguments.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Initial implementation; qualification status is retained in the LIB1 ledger.
-- Adapted from the retained AS3 field probes. Both overloads currently reuse
-- the existing exact Integer modular arithmetic, without copied algorithms.
#include "aldormath"

#library PrimeChecks "prime-verification.ao"
import from PrimeChecks;

PrimeFieldInterface ==> FiniteField with {
    coerce: Integer -> %;
        ++: Reduces any signed Integer modulo the characteristic.
    integer: Literal -> %;
    lift: % -> Natural;
        ++: The unique residue in $[0,p)$.
    check!: () -> ();
        ++: Checks primality explicitly; ordinary construction assumes it.
}

PrimeFieldCommon(P) ==> {
    characteristic: Natural == P;
    cardinality: Natural == characteristic;
    integer(l: Literal): % == coerce(integer(l)$Integer);
    check!(): () == primeCheck!(coerce(characteristic)$Natural);
    -(x: %): % == 0 - x;
    generator(): Generator % == generate {
        n: Integer := 0;
        p: Integer := coerce(characteristic)$Natural;
        while n < p repeat {
            yield coerce n;
            n := n + 1;
        }
    }
}

BigPrimeFieldBody(P) ==> {
    Rep == Integer;
    import from Rep, Natural;
    if P < 2 then error "PrimeField: modulus below two";
    if P ~= 2 and even? P then error "PrimeField: composite modulus";
    local bigModulus: Integer == coerce(P)$Natural;
    PrimeFieldCommon(P);
    coerce(x: Integer): % == per (x mod bigModulus);
    lift(x: %): Natural == coerce(rep x)$Natural;
    0: % == per 0;
    1: % == per 1;
    zero?(x: %): Bool == zero? rep x;
    (x: %) = (y: %): Bool == rep x = rep y;
    (x: %) + (y: %): % == coerce(rep x + rep y);
    (x: %) - (y: %): % == coerce(rep x - rep y);
    (x: %) * (y: %): % == coerce(rep x * rep y);
    inverse(x: %): % == {
        zero? x => error "PrimeField: inverse of zero";
        per invMod(rep x, bigModulus);
    }
}

-- Both public overloads currently share exact Integer residue arithmetic.
-- Native reduction is an unqualified retained experiment at checkpoint7ee135d8;
-- representation selection remains open and cannot change field semantics.
PrimeField(p: Nat): PrimeFieldInterface == add {
    import from Nat, Natural;
    BigPrimeFieldBody(coerce(p)$Natural);
}

PrimeField(p: Natural): PrimeFieldInterface == add BigPrimeFieldBody(p);

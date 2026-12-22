---- polynomial-euclidean.as: Shared field-polynomial Euclidean algorithms.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- The caller supplies a field inverse. Public callers require Field or use
-- their established Field condition; no new coefficient domain/view is made.
-- Internal owning-workspace callbacks keep the recurrence independent of
-- dense/sparse storage. Publication ends mutation of each private workspace.
local polynomialDivide(
    F: Ring, P: UnivariatePolynomialType(F, Natural), W: Type,
    invert: F -> F,
    copy: P -> W,
    workZero?: W -> Bool,
    workDegree: W -> Natural,
    workCoeff: (W, Natural) -> F,
    setWorkCoeff!: (W, Natural, F) -> (),
    publish: W -> P,
    zeroMessage: String
): (P, P) -> (P, P) == {
    import from F, P, Natural;
    (p: P, q: P): (P, P) +-> {
        zero? q => error zeroMessage;
        zero? p or degree p < degree q => (0, p);
        remainder := copy p;
        quotient := copy(0@P);
        m := degree q;
        leadingInverse := invert(lcoeff q);
        while not workZero?(remainder) and workDegree(remainder) >= m repeat {
            shift: Natural := workDegree(remainder) - m;
            scale: F := workCoeff(remainder, workDegree(remainder)) * leadingInverse;
            setWorkCoeff!(quotient, shift, scale);
            for term in terms q repeat {
                (c, e) := term;
                k := shift + e;
                setWorkCoeff!(remainder, k, workCoeff(remainder, k) - scale * c);
            }
        }
        (publish quotient, publish remainder);
    }
}

-- Universal fallback workspace; canonical polynomial storage can supply a
-- mutable array adapter to this same recurrence instead.
local portableDivision(F: Field, P: UnivariatePolynomialType(F, Natural)):
    (P, P) -> (P, P) == {
    W == Record(value: P);
    import from W, P, F, Natural;
    copy(p: P): W == [p];
    empty?(w: W): Bool == zero?(w.value);
    top(w: W): Natural == degree(w.value);
    coefficient(w: W, k: Natural): F == coeff(w.value, k);
    setCoefficient!(w: W, k: Natural, c: F): () == {
        w.value := w.value + monom(c - coeff(w.value, k), k);
    }
    publish(w: W): P == w.value;
    polynomialDivide(F, P, W, inverse$F, copy, empty?, top, coefficient,
                     setCoefficient!, publish, "Polynomial division: division by zero");
}

local polynomialGcd(F: Ring, P: UnivariatePolynomialType(F, Natural),
                    invert: F -> F, division: (P,P)->(P,P)): (P,P)->P == {
    import from P,F;
    (p:P,q:P):P +-> {
        while not zero? q repeat { (a,r):=division(p,q);p:=q;q:=r; }
        zero? p => 0;
        invert(lcoeff p)*p;
    }
}
local polynomialGcdex(F: Ring, P: UnivariatePolynomialType(F, Natural),
                      invert: F -> F, division: (P,P)->(P,P)): (P,P)->(P,P,P) == {
    import from P,F;
    (p:P,q:P):(P,P,P) +-> {
        a:P:=1;b:P:=0;c:P:=0;d:P:=1;
        while not zero? q repeat {
            (s,r):=division(p,q);
            aa:P:=a-s*c;bb:P:=b-s*d;
            p:=q;q:=r;a:=c;b:=d;c:=aa;d:=bb;
        }
        zero? p => (0,0,0);
        unit:=invert(lcoeff p);
        (unit*p,unit*a,unit*b);
    }
}

-- Internal reusable binary powering. No public category or index contract.
-- Multiplication and its identity are supplied explicitly so modular powers
-- and exact Natural cardinalities share the same mathematical recurrence.
local binaryPower(T: Type, x: T, n: Natural,
                  one: T, times: (T, T) -> T): T == {
    import from Natural;
    value: T := one;
    while n > 0 repeat {
        if n rem 2 = 1 then value := times(value, x);
        n := n quo 2;
        if n > 0 then x := times(x, x);
    }
    value;
}

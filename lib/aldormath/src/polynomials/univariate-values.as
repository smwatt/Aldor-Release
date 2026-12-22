---- univariate-values.as: Immutable dense central univariate polynomials.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"
#library PolynomialTypes "polynomial-type.ao"
import from PolynomialTypes;
import from Natural;
#include "polynomial-euclidean.as"

-- Distinct builder domains share their immutable-value replacement body.
local DensePolynomialBuilder(
    R: Ring, P: UnivariatePolynomialType(R, Natural),
    replace: (P, Natural, R) -> P
): UnivariatePolynomialBuilderType(R, P) == add {
    E == Natural;
#reinclude "polynomial-builder-body.as"
}
local SparsePolynomialBuilder(
    R: Ring, E: Join(TotallyOrderedType, AbelianMonoid, Lattice),
    P: UnivariatePolynomialType(R, E), replace: (P, E, R) -> P
): SparseUnivariatePolynomialBuilderType(R, E, P) == add {
#reinclude "polynomial-builder-body.as"
}

UnivariatePolynomial(R: Ring): UnivariatePolynomialType(R, Natural) with {
    if R has Field then EuclideanDomain;
    Builder: UnivariatePolynomialBuilderType(R, %);
} == add {
    Rep == Array R;
    P == %;
    import from Rep, Nat, Natural, Index, R;

    local count(p: %): Nat == length rep p;
    local rawCoeff(p: %, i: Nat): R == {
        i >= count p => 0;
        elt(rep p, coerce(i)$Index);
    }
    local allocate(n: Nat): Rep == {
        a := new(n)$Rep;
        i: Nat := 0;
        while i < n repeat { set!(a, coerce(i)$Index, 0); i := i + 1; }
        a;
    }
    local trim(a: Rep): % == {
        n := length a;
        while n > 0 and zero? elt(a, coerce(n - 1)$Index) repeat n := n - 1;
        n = length a => per a;
        b := new(n)$Rep;
        i: Nat := 0;
        while i < n repeat {
            set!(b, coerce(i)$Index, elt(a, coerce(i)$Index));
            i := i + 1;
        }
        per b;
    }
    local setCoefficient(p: %, k: Natural, c: R): % == {
        -- An absent zero coefficient does not require a representable index.
        zero? c and k >= coerce(count p)$Natural => p;
        i := toNat(k)$Natural;
        i = max$Nat => error "UnivariatePolynomial: exponent too large";
        n := max(count p, i + 1);
        a := allocate n;
        j: Nat := 0;
        while j < count p repeat {
            set!(a, coerce(j)$Index, rawCoeff(p, j));
            j := j + 1;
        }
        set!(a, coerce(i)$Index, c);
        trim a;
    }

    0: % == per(new(0)$Rep);
    1: % == coerce(1$R);
    coerce(c: R): % == monom(c, 0);
    monom(c: R, k: Natural): % == setCoefficient(0, k, c);
    zero?(p: %): Bool == count p = 0;
    coeff(p: %, k: Natural): R == {
        k >= coerce(count p)$Natural => 0;
        rawCoeff(p, toNat(k)$Natural);
    }
    degree(p: %): Natural == {
        zero? p => error "UnivariatePolynomial: degree of zero";
        coerce(count p - 1)$Natural;
    }
    tdegree(p: %): Natural == {
        zero? p => error "UnivariatePolynomial: trailing degree of zero";
        i: Nat := 0;
        while zero? rawCoeff(p, i) repeat i := i + 1;
        coerce(i)$Natural;
    }
    lcoeff(p: %): R == {
        zero? p => 0;
        rawCoeff(p, count p - 1);
    }
    tcoeff(p: %): R == {
        zero? p => 0;
        coeff(p, tdegree p);
    }
    reductum(p: %): % == {
        zero? p => 0;
        setCoefficient(p, degree p, 0);
    }
    terms(p: %): Generator Cross(R, Natural) == generate {
        i := count p;
        while i > 0 repeat {
            i := i - 1;
            c := rawCoeff(p, i);
            if not zero? c then yield (c, coerce(i)$Natural);
        }
    }
    (p: %) = (q: %): Bool == {
        count p ~= count q => false;
        i: Nat := 0;
        while i < count p repeat {
            if rawCoeff(p, i) ~= rawCoeff(q, i) then return false;
            i := i + 1;
        }
        true;
    }
    (p: %) + (q: %): % == {
        n := max(count p, count q);
        a := allocate n;
        i: Nat := 0;
        while i < n repeat {
            set!(a, coerce(i)$Index, rawCoeff(p, i) + rawCoeff(q, i));
            i := i + 1;
        }
        trim a;
    }
    -(p: %): % == {
        a := allocate count p;
        i: Nat := 0;
        while i < count p repeat {
            set!(a, coerce(i)$Index, -rawCoeff(p, i));
            i := i + 1;
        }
        trim a;
    }
    (p: %) - (q: %): % == p + (-q);
    (p: %) * (q: %): % == {
        zero? p or zero? q => 0;
        n := count p;
        m := count q;
        n > max$Nat - m + 1 => error "UnivariatePolynomial: product too large";
        a := allocate((n - 1) + m);
        i: Nat := 0;
        while i < n repeat {
            j: Nat := 0;
            while j < m repeat {
                k := coerce(i + j)$Index;
                set!(a, k, elt(a, k) + rawCoeff(p, i) * rawCoeff(q, j));
                j := j + 1;
            }
            i := i + 1;
        }
        trim a;
    }
    (c: R) * (p: %): % == {
        a := allocate count p;
        i: Nat := 0;
        while i < count p repeat {
            set!(a, coerce(i)$Index, c * rawCoeff(p, i));
            i := i + 1;
        }
        trim a;
    }
    (p: %) * (c: R): % == {
        a := allocate count p;
        i: Nat := 0;
        while i < count p repeat {
            set!(a, coerce(i)$Index, rawCoeff(p, i) * c);
            i := i + 1;
        }
        trim a;
    }

    Builder: UnivariatePolynomialBuilderType(R, P) ==
        DensePolynomialBuilder(R, P, setCoefficient);

    if R has Field then {
        local W == Record(storage: Rep, used: Nat);
        import from W;
        local copyWorkspace(p: P): W == {
            a := allocate count p;
            i: Nat := 0;
            while i < count p repeat {
                set!(a, coerce(i)$Index, rawCoeff(p, i));
                i := i + 1;
            }
            [a, count p];
        }
        local workspaceZero?(w: W): Bool == w.used = 0;
        local workspaceDegree(w: W): Natural == coerce(w.used - 1)$Natural;
        local workspaceCoeff(w: W, k: Natural): R == {
            k >= coerce(w.used)$Natural => 0;
            elt(w.storage, coerce(toNat(k)$Natural)$Index);
        }
        local setWorkspaceCoeff!(w: W, k: Natural, c: R): () == {
            zero? c and k >= coerce(w.used)$Natural => return;
            i := toNat(k)$Natural;
            i = max$Nat => error "UnivariatePolynomial: exponent too large";
            if i >= length(w.storage) then {
                a := allocate(i + 1);
                j: Nat := 0;
                while j < w.used repeat {
                    set!(a, coerce(j)$Index, elt(w.storage, coerce(j)$Index));
                    j := j + 1;
                }
                w.storage := a;
            }
            set!(w.storage, coerce(i)$Index, c);
            if i >= w.used and not zero? c then w.used := i + 1;
            while w.used > 0 and zero? elt(w.storage, coerce(w.used - 1)$Index) repeat
                w.used := w.used - 1;
        }
        local finishWorkspace(w: W): P == trim(w.storage);
        local division: (P, P) -> (P, P) == polynomialDivide(
            R, P, W, inverse$R, copyWorkspace, workspaceZero?, workspaceDegree,
            workspaceCoeff, setWorkspaceCoeff!, finishWorkspace,
            "UnivariatePolynomial: division by zero");
        local commonGcd: (P, P) -> P == polynomialGcd(R, P, inverse$R, division);
        local commonGcdex: (P, P) -> (P, P, P) == polynomialGcdex(R, P, inverse$R, division);

        divide(p: %, q: %): (%, %) == division(p, q);
        (quo)(p: %, q: %): % == { (a, b) := divide(p, q); a; }
        (rem)(p: %, q: %): % == { (a, b) := divide(p, q); b; }
        exactDivide(p: %, q: %): % == {
            (a, b) := divide(p, q);
            not zero? b => error "UnivariatePolynomial: nonexact division";
            a;
        }
        normalize(p: %): (%, %) == {
            zero? p => (1, 0);
            c := lcoeff p;
            (coerce c, inverse(c) * p);
        }
        gcd(p: %, q: %): % == commonGcd(p, q);
        gcdex(p: %, q: %): (%, %, %) == commonGcdex(p, q);
    }
}

-- Finite support over a general exponent monoid. The chosen total order sorts
-- terms; inf/sup remain the exponent lattice operations. Multiplication does
-- not assume that sorting order is compatible with addition or is a well-order.
SparseUnivariatePolynomial(
    R: Ring,
    E: Join(TotallyOrderedType, AbelianMonoid, Lattice)
): UnivariatePolynomialType(R, E) with {
    Builder: SparseUnivariatePolynomialBuilderType(R, E, %);
} == add {
    Node == Pair(E, R);
    Rep == List Node;
    P == %;
    import from Node, Rep, E, R;

    local change(xs: Rep, e: E, c: R, accumulate?: Bool): Rep == {
        accumulate? and zero? c => xs;
        empty? xs => {
            zero? c => xs;
            cons(pair(e, c)$Node, xs);
        }
        n := head xs;
        k := first n;
        e > k => {
            zero? c => xs;
            cons(pair(e, c)$Node, xs);
        }
        e = k => {
            value: R := if accumulate? then second(n) + c else c;
            zero? value => tail xs;
            cons(pair(e, value)$Node, tail xs);
        }
        cons(n, change(tail xs, e, c, accumulate?));
    }
    local setCoefficient(p: %, e: E, c: R): % == per change(rep p, e, c, false);
    local merge(xs: Rep, ys: Rep): Rep == {
        empty? xs => ys;
        empty? ys => xs;
        a := head xs;
        b := head ys;
        first(a) > first(b) => cons(a, merge(tail xs, ys));
        first(a) < first(b) => cons(b, merge(xs, tail ys));
        c: R := second(a) + second(b);
        rest := merge(tail xs, tail ys);
        zero? c => rest;
        cons(pair(first a, c)$Node, rest);
    }
    local mapCoefficients(p: %, f: R -> R): % == {
        reversed: Rep := empty;
        for n in generator rep p repeat {
            c := f(second n);
            if not zero? c then reversed := cons(pair(first n, c)$Node, reversed);
        }
        result: Rep := empty;
        for n in generator reversed repeat result := cons(n, result);
        per result;
    }

    0: % == per empty;
    1: % == coerce(1$R);
    coerce(c: R): % == monom(c, 0$E);
    monom(c: R, e: E): % == {
        zero? c => 0;
        per cons(pair(e, c)$Node, empty);
    }
    zero?(p: %): Bool == empty? rep p;
    coeff(p: %, e: E): R == {
        xs := rep p;
        while not empty? xs repeat {
            n := head xs;
            e > first n => return 0;
            e = first n => return second n;
            xs := tail xs;
        }
        0;
    }
    degree(p: %): E == {
        zero? p => error "SparseUnivariatePolynomial: degree of zero";
        first head rep p;
    }
    local trailingNode(p: %): Node == {
        zero? p => error "SparseUnivariatePolynomial: trailing degree of zero";
        xs := rep p;
        while not empty? tail xs repeat xs := tail xs;
        head xs;
    }
    tdegree(p: %): E == first trailingNode p;
    lcoeff(p: %): R == {
        zero? p => 0;
        second head rep p;
    }
    tcoeff(p: %): R == {
        zero? p => 0;
        second trailingNode p;
    }
    reductum(p: %): % == {
        zero? p => 0;
        per tail rep p;
    }
    terms(p: %): Generator Cross(R, E) == generate {
        for n in generator rep p repeat yield (second n, first n);
    }
    (p: %) = (q: %): Bool == {
        xs := rep p;
        ys := rep q;
        while not empty? xs and not empty? ys repeat {
            a := head xs;
            b := head ys;
            if first(a) ~= first(b) or second(a) ~= second(b) then return false;
            xs := tail xs;
            ys := tail ys;
        }
        empty? xs and empty? ys;
    }
    (p: %) + (q: %): % == per merge(rep p, rep q);
    -(p: %): % == mapCoefficients(p, (c: R): R +-> -c);
    (p: %) - (q: %): % == p + (-q);
    (p: %) * (q: %): % == {
        result: Rep := empty;
        for a in generator rep p repeat {
            for b in generator rep q repeat {
                result := change(result, first(a) + first(b),
                                 second(a) * second(b), true);
            }
        }
        per result;
    }
    (c: R) * (p: %): % == mapCoefficients(p, (a: R): R +-> c * a);
    (p: %) * (c: R): % == mapCoefficients(p, (a: R): R +-> a * c);

    Builder: SparseUnivariatePolynomialBuilderType(R, E, P) ==
        SparsePolynomialBuilder(R, E, P, setCoefficient);
}

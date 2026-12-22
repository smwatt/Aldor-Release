---- sparse-polynomials.as: Sparse support and independent exponent structures.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library PolynomialGeneric "polynomial-generic.ao"
#library GenericMath "generic.ao"
#library MatrixFixture "matrix-fixture.ao"
import from PolynomialValues, PolynomialGeneric, GenericMath, MatrixFixture;
import from SingleInteger, Natural, Integer;

checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    if not ok then {
        print << "Failed sparse assertion " << (checks + 1) << newline;
        error "Sparse polynomial assertion";
    }
    checks := checks + 1;
}

TestExponentPair: Join(TotallyOrderedType, AbelianMonoid, Lattice) with {
    exponent: (Natural, Natural) -> %;
} == add {
    Rep == Record(x: Natural, y: Natural);
    import from Rep, Natural;
    exponent(x: Natural, y: Natural): % == per [x, y];
    0: % == exponent(0, 0);
    (a: %) = (b: %): Bool == rep(a).x = rep(b).x and rep(a).y = rep(b).y;
    (a: %) < (b: %): Bool == rep(a).x < rep(b).x or
        (rep(a).x = rep(b).x and rep(a).y < rep(b).y);
    (a: %) <= (b: %): Bool == a < b or a = b;
    (a: %) + (b: %): % == exponent(rep(a).x + rep(b).x, rep(a).y + rep(b).y);
    inf(a: %, b: %): % == exponent(min(rep(a).x, rep(b).x), min(rep(a).y, rep(b).y));
    sup(a: %, b: %): % == exponent(max(rep(a).x, rep(b).x), max(rep(a).y, rep(b).y));
}

-- This exponent monoid meets the frozen basic interface; its total order is
-- not preserved by addition. The corresponding monoid algebra has zero divisors.
TestCyclicExponent: Join(TotallyOrderedType, AbelianMonoid, Lattice) with {
    one: %;
} == add {
    Rep == SingleInteger;
    import from Rep;
    0: % == per 0;
    one: % == per 1;
    (a: %) = (b: %): Bool == rep(a) = rep(b);
    (a: %) < (b: %): Bool == rep(a) < rep(b);
    (a: %) <= (b: %): Bool == a < b or a = b;
    (a: %) + (b: %): % == if a = b then 0 else one;
    inf(a: %, b: %): % == if a < b then a else b;
    sup(a: %, b: %): % == if a < b then b else a;
}

P == SparseUnivariatePolynomial(Integer, Natural);
B == Builder$P;
import from P, B;
big: Natural := 999999999999999999999999999999999999999999;
x: P := monom(1, 1);
p: P := monom(7, big) + monom(3, 2) + coerce(-2@Integer);
q: P := monom(-7, big) + monom(2, 1) + coerce(5@Integer);
check(degree p = big and tdegree p = 0);
check(lcoeff p = 7 and tcoeff p = -2);
check(coeff(p, big) = 7 and coeff(p, big + 1) = 0);
check(p + q = monom(3, 2) + monom(2, 1) + coerce(3@Integer));
check(p + q = q + p);
check(p + (-p) = 0);
check(p * 0@P = 0 and 0@P * p = 0);
check((p + q) * x = p * x + q * x);
check(coeff(p * x, big + 1) = 7);
check(degree reductum p = 2);
check(reductum(0@P) = 0 and lcoeff(0@P) = 0 and tcoeff(0@P) = 0);
check(termsAgree?(p)$PolynomialClient(Integer, Natural, P));
check(sorted?(p)$PolynomialClient(Integer, Natural, P));
count: SingleInteger := 0;
for term in terms p repeat count := count + 1;
check(count = 3);
for term in terms(0@P) repeat check(false);
b := new(p)$B;
setCoeff!(b, big, 0);
published := build! b;
check(degree published = 2 and coeff(p, big) = 7);
check(build! b = 0);
addCoeff!(b, big, 13);
check(coeff(build! b, big) = 13);
copyBuilder := new(published)$B;
addCoeff!(copyBuilder, 2, -3);
check(degree(build! copyBuilder) = 0 and degree published = 2);
check(combine!(b, 2@Integer, p)$ModuleClient(Integer, P, B) = 2@Integer * p);
check(build! b = 0);

checkExponentPair(): () == {
    E == TestExponentPair;
    S == SparseUnivariatePolynomial(Integer, E);
    import from E, S;
    a: E := exponent(1, 0);
    right: E := exponent(0, 1);
    check(a > right);
    check(inf(a, right) = 0 and sup(a, right) = exponent(1, 1));
    f: S := monom(1, a) + monom(1, right);
    square: S := f * f;
    check(degree square = exponent(2, 0));
    check(tdegree square = exponent(0, 2));
    check(coeff(square, exponent(1, 1)) = 2);
    check(coeff(square, exponent(0, 0)) = 0);
    check(termsAgree?(square)$PolynomialClient(Integer, E, S));
    check(sorted?(square)$PolynomialClient(Integer, E, S));
}
checkExponentPair();

checkNoncommutative(): () == {
    R == TestMatrix;
    S == SparseUnivariatePolynomial(R, Natural);
    import from R, S;
    a: R := matrix(1, 1, 0, 1);
    right: R := matrix(1, 0, 1, 1);
    f: S := monom(a, 1);
    g: S := monom(right, 2);
    check(a * right ~= right * a);
    check(coeff(f * g, 3) = a * right);
    check(coeff(g * f, 3) = right * a);
    check(coeff(a * g, 2) = a * right);
    check(coeff(g * a, 2) = right * a);
}
checkNoncommutative();

checkCyclic(): () == {
    Q == QuotientField Integer;
    E == TestCyclicExponent;
    S == SparseUnivariatePolynomial(Q, E);
    import from Q, E, S;
    x: S := monom(1@Q, one$E);
    check(x * x = 1);
    check((1@S + x) * (1@S - x) = 0);
    check(not (S has IntegralDomain));
    check(not (S has EuclideanDomain));
    check(termsAgree?(x * x)$PolynomialClient(Q, E, S));
    check(sorted?(1@S + x)$PolynomialClient(Q, E, S));
}
checkCyclic();
print << "AldorMath sparse PASS=" << checks << " FAIL=0 SKIP=0" << newline;

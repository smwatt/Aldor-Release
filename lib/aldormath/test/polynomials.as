---- polynomials.as: Central coefficients, Euclidean laws and builder publication.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library GenericMath "generic.ao"
#library MatrixFixture "matrix-fixture.ao"
import from PolynomialValues, GenericMath, MatrixFixture;
import from SingleInteger, Natural, Integer;

checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    if not ok then {
        print << "Failed polynomial assertion " << (checks + 1) << newline;
        error "AldorMath polynomial assertion";
    }
    checks := checks + 1;
}

check(Natural has Lattice);
check(inf(2@Natural, 3@Natural) = 2);
check(sup(2@Natural, 3@Natural) = 3);
P == UnivariatePolynomial Integer;
import from P;
x: P := monom(1, 1);
p: P := monom(3, 4) + monom(-2, 2) + monom(5, 1);
check(not (P has EuclideanDomain));
check(coeff(p, 4) = 3 and coeff(p, 3) = 0);
check(coeff(p, 999999999999999999999999999999999999@Natural) = 0);
check(degree p = 4 and tdegree p = 1);
check(lcoeff p = 3 and tcoeff p = 5);
check(reductum p = monom(-2, 2) + monom(5, 1));
check(reductum(0@P) = 0);
check(lcoeff(0@P) = 0 and tcoeff(0@P) = 0);
check(p + (-p) = 0);
check((x + coerce(1@Integer)) * (x - coerce(1@Integer)) =
      monom(1, 2) - coerce(1@Integer));
check((p * 0@P) = 0 and (0@P * p) = 0);
termCount: SingleInteger := 0;
previous: Natural := 5;
for term in terms p repeat {
    (c: Integer, e: Natural) := term;
    check(c ~= 0 and e < previous and c = coeff(p, e));
    previous := e;
    termCount := termCount + 1;
}
check(termCount = 3);
for term in terms(0@P) repeat check(false);

B == Builder$P;
import from B;
b := new()$B;
setCoeff!(b, 3, 7);
addCoeff!(b, 3, -7);
check(build! b = 0);
setCoeff!(b, 2, 9);
published := build! b;
setCoeff!(b, 2, 4);
check(coeff(published, 2) = 9);
check(coeff(build! b, 2) = 4);
copyBuilder := new(published)$B;
setCoeff!(copyBuilder, 2, 6);
check(coeff(published, 2) = 9);
check(coeff(build! copyBuilder, 2) = 6);
clear! b;
check(combine!(b, 2@Integer, p)$ModuleClient(Integer, P, B) = 2@Integer * p);
check(build! b = 0);

checkNoncommutative(): () == {
    CoeffRing == TestMatrix;
    S == UnivariatePolynomial CoeffRing;
    import from CoeffRing, S;
    a: CoeffRing := matrix(1, 1, 0, 1);
    right: CoeffRing := matrix(1, 0, 1, 1);
    f: S := monom(a, 1);
    g: S := monom(right, 1);
    check(a * right ~= right * a);
    check(coeff(f * g, 2) = a * right);
    check(coeff(g * f, 2) = right * a);
    check(coeff(a * g, 1) = a * right);
    check(coeff(g * a, 1) = right * a);
    z: S := monom(1@CoeffRing, 1);
    check(z * coerce(a) = coerce(a) * z);
}
checkNoncommutative();

checkField(): () == {
    Q == QuotientField Integer;
    S == UnivariatePolynomial Q;
    import from Q, S;
    x: S := monom((coerce(1@Integer)$Q), 1);
    one: S := 1;
    common: S := x - one;
    f: S := common * common * (x + coerce((coerce(2@Integer)$Q)));
    g: S := common * (x + coerce((coerce(3@Integer)$Q)));
    check(S has EuclideanDomain);
    check(gcd(f, g) = common);
    check(bezout?(f, g)$EuclideanClient(S));
    (q, r) := divide(f * g + one, g);
    check(q = f and r = one);
    check(exactDivide(f * g, g) = f);
    check(gcd(0@S, 0@S) = 0);
    (gg, u, v) := gcdex(0@S, 0@S);
    check(gg = 0 and u = 0 and v = 0);
    (unit, normal) := normalize((coerce(2@Integer)$Q) * x + coerce((coerce(4@Integer)$Q)));
    check(unit = coerce((coerce(2@Integer)$Q)) and normal = x + coerce((coerce(2@Integer)$Q)));
    (unit2, normal2) := normalize normal;
    check(unit2 = 1 and normal2 = normal);
    check(lcm(f, g) * common = f * g);
}
checkField();
print << "AldorMath polynomial PASS=" << checks << " FAIL=0 SKIP=0" << newline;

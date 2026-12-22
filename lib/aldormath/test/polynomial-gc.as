---- polynomial-gc.as: Immutable rational coefficients survive builder reuse and GC.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, SingleInteger, Natural, Integer;
import { as1Collect: () -> (); } from Foreign C;
Q == QuotientField Integer;
P == UnivariatePolynomial Q;
B == Builder$P;
import from Q, P, B;
large:Q := fraction(123456789012345678901234567890@Integer, 17@Integer);
published:P := monom(large, 2) + monom(1@Q, 0);
builder:B := new(published)$B;
verify(ok:Bool):()=={if not ok then error "Polynomial GC value failure";}
checks:SingleInteger := 0;
expected:Q := 1;
for i in 1..5 repeat {
    setCoeff!(builder, 2, expected);
    current:P := build! builder;
    as1Collect();
    verify(coeff(published, 2) = large);
    verify(coeff(published, 0) = 1@Q);
    verify(coeff(current, 2) = expected);
    verify(zero? build! builder);
    expected := expected + 1;
    checks := checks + 4;
}
print << "Polynomial GC PASS=" << checks << " FAIL=0 SKIP=0" << newline;

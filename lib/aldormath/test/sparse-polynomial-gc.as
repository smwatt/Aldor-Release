---- sparse-polynomial-gc.as: Shared immutable support and coefficients survive GC.
#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, SingleInteger, Natural, Integer;
import { as1Collect: () -> (); } from Foreign C;
Q == QuotientField Integer;
P == SparseUnivariatePolynomial(Q, Natural);
B == Builder$P;
import from Q, P, B;
big:Natural := 999999999999999999999999999999999999999999;
large:Q := fraction(123456789012345678901234567890@Integer, 17@Integer);
published:P := monom(large, big) + coerce(1@Q);
sharedTail:P := reductum published;
builder:B := new(published)$B;
expected:Q := 1;
verify(ok:Bool):()=={if not ok then error "Polynomial GC value failure";}
checks:SingleInteger := 0;
for i in 1..5 repeat {
    setCoeff!(builder, big, expected);
    current:P := build! builder;
    as1Collect();
    verify(coeff(published, big) = large);
    verify(sharedTail = 1@P);
    verify(coeff(current, big) = expected);
    verify(zero? build! builder);
    expected := expected + 1;
    checks := checks + 4;
}
print << "Sparse polynomial GC PASS=" << checks << " FAIL=0 SKIP=0" << newline;

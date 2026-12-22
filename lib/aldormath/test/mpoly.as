#include "aldormath"
import from Natural;

F == PrimeField(2);
P == SparseUnivariatePolynomial(F, Natural);
import from F, P;

α == monom(1,1);
p == α^3 + α + 1;
K == SimpleAlgebraicExtension(F, P, p);

import from SingleInteger;
checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "AldorMath Monoid power assertion";
    checks := checks + 1;
}

verify(α^0 = 1);
verify(α^1 = α);
verify(α^3 = monom(1, 3));
verify(p = monom(1, 3) + monom(1, 1) + 1);
verify((α + 1)^4 = α^4 + 1);
verify(cardinality$K = 8);
r: K == root$K;
verify(r^3 = r + 1);
verify(r^7 = 1);
print << "AldorMath Monoid polynomial PASS=" << checks << " FAIL=0 SKIP=0" << newline;

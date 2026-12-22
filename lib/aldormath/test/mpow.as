#include "aldormath"
#library PowerFixture "mpowprov.ao"
import from PowerFixture, Integer, Natural, SingleInteger;
M == PowerMatrix;
import from M;

checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "AldorMath Monoid power assertion";
    checks := checks + 1;
}

a: M == matrix(1, 1, 1, 0);
z: M == matrix(0, 0, 0, 0);
verify(a^0 = 1);
verify(a^1 = a);
verify(a^2 = a * a);
verify(a^3 = matrix(3, 2, 2, 1));
verify(a^10 = matrix(89, 55, 55, 34));
verify(naturalPower(M, a, 13) = matrix(377, 233, 233, 144));
verify(z^0 = 1);
verify(z^5 = z);
-- A power well beyond one word must need only logarithmically many products.
swap: M == matrix(0, 1, 1, 0);
verify(swap^18446744073709551616 = 1);
verify(swap^18446744073709551617 = swap);
print << "AldorMath Monoid power PASS=" << checks << " FAIL=0 SKIP=0" << newline;

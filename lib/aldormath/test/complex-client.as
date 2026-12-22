---- complex.as: Explicit candidate qualification, not in the registered archive.
#include "aldormath"
#library Candidate "complex-values.ao"
#library MatrixFixture "matrix-fixture.ao"
import from Candidate, MatrixFixture, Integer, TestMatrix, SingleInteger;
checks: SingleInteger := 0;
check(ok: Bool): () == {
    free checks;
    not ok => error "Complex assertion";
    checks := checks + 1;
}
a := matrix(1, 1, 0, 1);
b := matrix(1, 0, 1, 1);
c := matrix(2, 0, 0, 3);
Gaussian == Complex Integer;
import from Gaussian;
z := complex(3@Integer, 4@Integer);
check(real(z * conj z) = 25);
check(imag(z * conj z) = 0);
check(norm z = 25);
check(abs z = 5);
check(real(z * z) = -7 and imag(z * z) = 24);
check(Gaussian has CommutativeRing);
check(not (Gaussian has Field));

MatrixComplex == Complex TestMatrix;
import from MatrixComplex;
left := complex(a, b);
right := complex(c, 1@TestMatrix);
check(real(left * right) = a * c - b);
check(imag(left * right) = a + b * c);
check(not (MatrixComplex has CommutativeRing));

Q == QuotientField Integer;
check(not (Complex(Q) has Field));
print << "AldorMath complex PASS=" << checks << " FAIL=0 SKIP=0" << newline;

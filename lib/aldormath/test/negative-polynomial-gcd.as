#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, Integer, Natural;
P == UnivariatePolynomial Integer;
wrong:P := gcd(1@P, 1@P)$P;

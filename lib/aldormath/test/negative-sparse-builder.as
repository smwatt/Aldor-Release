#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, Integer, Natural;
Dense == UnivariatePolynomial Integer;
Sparse == SparseUnivariatePolynomial(Integer, Natural);
D == Builder$Dense;
S == Builder$Sparse;
b:S := new()$S;
wrong:D := b;

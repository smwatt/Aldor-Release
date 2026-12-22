#include "aldormath"
#library PolynomialValues "univariate-values.ao"
import from PolynomialValues, Integer, Natural;
Q == QuotientField Integer;
PI == UnivariatePolynomial Integer;
PQ == UnivariatePolynomial Q;
BI == Builder$PI;
BQ == Builder$PQ;
b:BI := new()$BI;
wrong:BQ := b;

---- square-alias.as: Exact-domain alias probe, not a second matrix domain.
#include "aldormath"
#library MatrixTypes "matrix-type.ao"
#library MatrixValues "matrix-values.ao"
import from MatrixTypes,MatrixValues;

define SquareMatrix(bounds: ClosedRange, R: Ring): Ring ==
    Matrix(bounds,bounds,R);

---- matrix-client.as: Separately compiled generic module/default consumer.
#include "aldormath"
#library VectorValues "vector-values.ao"
#library MatrixTypes "matrix-type.ao"
import from VectorValues, MatrixTypes;
MatrixClient(R: Ring, rb: ClosedRange, cb: ClosedRange,
             M: MatrixType(rb,cb,R)): with {
    combine: (R,M,M,M) -> M;
    rowAction: (Vector(rb,R), M) -> Vector(cb,R);
    columnAction: (M, Vector(cb,R)) -> Vector(rb,R);
} == add {
    import from M;
    combine(c:R,x:M,y:M,z:M):M == c * (x + y + z) - c*x;
    rowAction(v:Vector(rb,R),m:M):Vector(cb,R) == v*m;
    columnAction(m:M,v:Vector(cb,R)):Vector(rb,R) == m*v;
}

MatrixBuilderClient(R: Ring, rb: ClosedRange, cb: ClosedRange,
                    M: MatrixType(rb,cb,R), B: MatrixBuilderType(R,M)): with {
    accumulate: (R, M, M) -> M;
} == add {
    import from B;
    accumulate(c: R, x: M, y: M): M == {
        b := new()$B;
        addMultiple!(b,c,x);
        sub!(b,y);
        build! b;
    }
}

MatrixFillingClient(R: Ring, rb: ClosedRange, cb: ClosedRange,
                    M: MatrixType(rb,cb,R), B: MatrixBuilderType(R,M)): with {
    filled: R -> M;
} == add {
    import from B;
    filled(c: R): M == build!(new(c)$B)$B;
}

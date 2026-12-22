---- mrgeneric.as: Future general-Type Matrix value consumer contract.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Source-only restoration target; current MatrixType requires Ring.
#include "aldormath"
#library MatrixTypes "matrix-type.ao"
import from MatrixTypes;

MatrixValueClient(T: Type, rows: ClosedRange, columns: ClosedRange,
                  M: MatrixType(rows,columns,T)): with {
    make: ((Int,Int) -> T) -> M;
    at: (M,Int,Int) -> T;
} == add {
    make(f: (Int,Int) -> T): M == matrix(f)$M;
    at(m: M, i: Int, j: Int): T == elt(m,i,j)$M;
}

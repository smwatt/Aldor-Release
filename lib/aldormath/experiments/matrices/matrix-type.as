---- matrix-type.as: Interim Ring-constrained fixed-range matrix contract.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"
#library VectorValues "vector-values.ao"
import from VectorValues;

import from ClosedRange;
define MatrixType(rows: ClosedRange, columns: ClosedRange, R: Ring): Category
== Bimodule(R, R) with {
    elt: (%, Int, Int) -> R;
    matrix: ((Int, Int) -> R) -> %;
    *: (Vector(rows, R), %) -> Vector(columns, R);
    *: (%, Vector(columns, R)) -> Vector(rows, R);
    prod: (inner: ClosedRange,
           M1: MatrixType(rows, inner, R),
           M2: MatrixType(inner, columns, R)) -> (M1, M2) -> %;
    transpose: (Source: MatrixType(columns, rows, R)) -> Source -> %;
    if rows = columns then Ring;
}

define MatrixBuilderType(R: Ring, P: LeftModule R): Category
== ModuleBuilder(R, P) with {
    new: () -> %;
    new: R -> %;
    new: P -> %;
    elt: (%, Int, Int) -> R;
    set!: (%, Int, Int, R) -> ();
    addElt!: (%, Int, Int, R) -> ();
}

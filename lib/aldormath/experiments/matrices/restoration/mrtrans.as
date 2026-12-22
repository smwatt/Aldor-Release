---- mrtrans.as: Future nonnumeric dependent-curried transpose client.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- This requires both general-Type library restoration and curried-result support.
#include "aldormath"
#library MatrixValues "matrix-values.ao"
import from MatrixValues, Int, ClosedRange, String, SingleInteger;
rows: ClosedRange == (-1@Int)..(0@Int);
columns: ClosedRange == (3@Int)..(5@Int);
M == Matrix(rows,columns,String);
MT == Matrix(columns,rows,String);
import from M, MT;
checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "Matrix restoration transpose failed";
    checks := checks + 1;
}
a: M := matrix((i:Int,j:Int):String +-> { i < 0 => "north"; "south"; })$M;
t: MT := (transpose(M)$MT)(a);
verify(elt(t,3,-1)$MT = "north");
verify(elt(t,5,0)$MT = "south");
print << "Matrix restoration transpose PASS=" << checks << " FAIL=0 SKIP=0" << newline;

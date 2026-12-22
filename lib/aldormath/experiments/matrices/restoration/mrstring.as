---- mrstring.as: Future String Matrix values and filling-builder client.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Unexecuted restoration contract; not a passing current Ring Matrix client.
#include "aldormath"
#library MatrixValues "matrix-values.ao"
#library RestoreClients "mrgeneric.ao"
import from MatrixValues, RestoreClients, Int, ClosedRange, String, SingleInteger;

rows: ClosedRange == (-1@Int)..(0@Int);
columns: ClosedRange == (3@Int)..(5@Int);
M == Matrix(rows,columns,String);
C == MatrixValueClient(String,rows,columns,M);
B == Builder$M;
import from M, C, B;

checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "Matrix restoration String failed";
    checks := checks + 1;
}
a: M := make((i:Int,j:Int):String +-> { i < 0 => "north"; "south"; })$C;
verify(at(a,-1,3)$C = "north");
verify(at(a,0,5)$C = "south");
b: B := new("fill")$B;
set!(b,-1,3,"changed");
x: M := build! b;
verify(at(x,-1,3)$C = "changed");
verify(at(x,0,5)$C = "fill");
for i in rows repeat for j in columns repeat set!(b,i,j,"reuse");
y: M := build! b;
verify(at(x,0,5)$C = "fill");
verify(at(y,0,5)$C = "reuse");
verify(at(a,-1,3)$C = "north");
print << "Matrix restoration String PASS=" << checks << " FAIL=0 SKIP=0" << newline;

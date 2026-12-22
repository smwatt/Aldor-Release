---- mrnat.as: Future Natural Matrix ordinary value client.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- No Ring or new square-Semiring membership is asserted by this value client.
#include "aldormath"
#library MatrixValues "matrix-values.ao"
#library RestoreClients "mrgeneric.ao"
import from MatrixValues, RestoreClients, Int, ClosedRange, Natural, SingleInteger;

rows: ClosedRange == (4@Int)..(5@Int);
columns: ClosedRange == (-2@Int)..(-1@Int);
M == Matrix(rows,columns,Natural);
C == MatrixValueClient(Natural,rows,columns,M);
import from M, C;
checks: SingleInteger := 0;
verify(ok: Bool): () == {
    free checks;
    if not ok then error "Matrix restoration Natural failed";
    checks := checks + 1;
}
a: M := make((i:Int,j:Int):Natural +-> { i = 4 => 2; 5; })$C;
verify(at(a,4,-2)$C = 2@Natural);
verify(at(a,5,-1)$C = 5@Natural);
print << "Matrix restoration Natural PASS=" << checks << " FAIL=0 SKIP=0" << newline;

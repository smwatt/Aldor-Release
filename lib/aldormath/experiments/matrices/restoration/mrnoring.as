---- mrnoring.as: Future static rejection after String Matrix values qualify.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Current Ring-constructor rejection is NOT the intended negative-control pass.
-- First require the restored String value client to compile and execute.
#include "aldormath"
#library MatrixValues "matrix-values.ao"
import from MatrixValues, Int, ClosedRange;
r: ClosedRange == (0@Int)..(1@Int);
M == Matrix(r,r,String);
requireRing(R: Ring): Bool == true;
print << requireRing(M) << newline;

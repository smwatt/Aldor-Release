#pile
-- Build 36: tail calls under dynamic fluid bindings and exception handlers.
-- Compare interpreter (testint) with compiled execution (testrun).
--> testcomp
--> testint
--> testrun -l axllib

#include "axllib.as"
macro SI == SingleInteger
import from SI, String

readFluid(): SI == {
    fluid x: SI;
    x
}

-- Explicit returns are required: implicit block results lower through locals.
-- Binding-bearing calls deliberately retain ordinary frames (Build 36 fallback).
-- Initialize before the terminal check: DFluid binds on function entry.
boundStep(n: SI): SI == {
    fluid x: SI := n;
    if n = 1 then return readFluid();
    return boundStep(n - 1)
}

normalTest(): SI == {
    fluid x: SI := 77;
    print << boundStep(100) << newline;  -- innermost x = 1
    readFluid()                            -- restored x = 77
}

define TailFailure: Category == Exception with;
TailFailure: TailFailure@Category == add;

throwBoundStep(n: SI): SI == {
    if n = 0 then throw TailFailure;
    fluid x: SI := n;
    return throwBoundStep(n - 1)
}

exceptionTest(): SI == {
    fluid x: SI := 88;
    try throwBoundStep(100) catch e in {
        e has TailFailure => readFluid();  -- handler sees x = 88
        true => throw e;
        never;
    } finally {
        print << "finally" << newline;
    }
}

print << normalTest() << newline;
print << exceptionTest() << newline;
-- Expected output:
-- 1
-- 77
-- finally
-- 88

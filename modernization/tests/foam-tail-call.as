-- Build 36: FOAM interpreter direct-tail-call regression.
-- Run with the interpreter and with generated C; compare the printed output.
-- A separately inspected .fm output must confirm Return(CCall/OCall).
#pile
#include "axllib.as"

macro SI == SingleInteger

import from SI, String

tailCount(n: SI, acc: SI): SI == {
    if n = 0 then return acc;
    return tailCount(n - 1, acc + 1)
}

nonTailCount(n: SI): SI == {
    n = 0 => 0;
    1 + nonTailCount(n - 1)
}

readFluid(): SI == {
    fluid x: SI;
    x
}

tailWithFluid(n: SI): SI == {
    fluid x: SI := n;
    readFluid()
}

print << tailCount(1000000, 0) << newline
print << nonTailCount(50) << newline
print << tailWithFluid(17) << newline

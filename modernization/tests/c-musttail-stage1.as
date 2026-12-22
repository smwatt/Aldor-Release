-- Build 39D Stage 1 C musttail acceptance.
#pile
#include "axllib.as"

macro SI == SingleInteger
import from SI, String

zero(): SI == 42
one(x: SI): SI == x
three(a: SI, b: SI, c: SI): SI == a + b + c

tailCount(n: SI, acc: SI): SI == {
    if n = 0 then return acc;
    return tailCount(n - 1, acc + 1)
}

nonTailCount(n: SI): SI == {
    n = 0 => 0;
    1 + nonTailCount(n - 1)
}

print << zero() << newline
print << one(7) << newline
print << three(10, 20, 12) << newline
print << tailCount(2000000, 0) << newline
print << nonTailCount(50) << newline

-- Build 39D Stage 2B indirect generic closure musttail acceptance.
#pile
#include "axllib.as"

macro SI == SingleInteger
import from SI, String

evenRef: (SI, SI) -> SI == evenStep
oddRef: (SI, SI, SI) -> SI == oddStep
zeroRef: () -> SI == zeroStep
unaryRef: SI -> SI == unaryStep

evenStep(n: SI, acc: SI): SI == {
    if n = 0 then return acc;
    return oddRef(n - 1, acc + 1, 17)
}

oddStep(n: SI, acc: SI, marker: SI): SI == {
    if n = 0 then return acc;
    return evenRef(n - 1, acc + 1)
}

nested(n: SI): SI == {
    if n = 0 then return 0;
    1 + nested(n - 1)
}

ordinaryClosure(n: SI, acc: SI): SI == evenRef(n, acc) + 1
zeroStep(): SI == 40
unaryStep(n: SI): SI == n
ordinaryZero(): SI == zeroRef() + 2
ordinaryUnary(n: SI): SI == unaryRef(n) + 1
ordinaryThree(n: SI, acc: SI, marker: SI): SI == oddRef(n, acc, marker) + 1

print << evenStep(2000000, 0) << newline
print << nested(20) << newline
print << ordinaryClosure(0, 19) << newline
print << ordinaryZero() << newline
print << ordinaryUnary(19) << newline
print << ordinaryThree(0, 19, 17) << newline

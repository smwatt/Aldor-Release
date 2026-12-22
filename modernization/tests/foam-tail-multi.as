#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

nextA: (SI, SI, SI) -> (SI, SI) == a
nextB: (SI, SI, SI, SI) -> (SI, SI) == b

a(n: SI, x: SI, y: SI): (SI, SI) == {
    if n = 0 then return (x, y);
    return nextB(n - 1, x, y, 0)
}

b(n: SI, x: SI, y: SI, ignored: SI): (SI, SI) == {
    if n = 0 then return (x, y);
    return nextA(n - 1, x + 1, y + 1)
}

main(): SI == {
    (x, y) := nextA(2000000, 1, 2);
    return x + y
}

print << main() << newline

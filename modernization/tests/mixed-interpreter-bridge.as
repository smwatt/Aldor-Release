-- Stage 4B: first-class interpreted closure entry bridge, interpreter harness.
#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

zero(): SI == 40
unary(x: SI): SI == x
binary(x: SI, y: SI): SI == x
ternary(x: SI, y: SI, z: SI): SI == x

apply1(f: SI -> SI, x: SI): SI == f(x)
apply2(f: (SI, SI) -> SI, x: SI, y: SI): SI == f(x, y)
pass(f: SI -> SI): SI -> SI == f
nested(f: SI -> SI, x: SI): SI == apply1(pass(f), apply1(f, x))

zeroRef: () -> SI == zero
unaryRef: SI -> SI == unary
binaryRef: (SI, SI) -> SI == binary
ternaryRef: (SI, SI, SI) -> SI == ternary
returned: SI -> SI := pass(unaryRef)

print << zeroRef() << newline
print << apply1(unaryRef, 41) << newline
print << apply2(binaryRef, 20, 22) << newline
print << ternaryRef(10, 20, 12) << newline
print << returned(41) << newline
print << nested(unaryRef, 40) << newline

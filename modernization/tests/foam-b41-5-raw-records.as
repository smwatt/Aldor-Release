#pile
#include "axllib.as"
import from SingleInteger, Boolean, DoubleFloat
rawRoundTrip(A: BasicType, B: BasicType, a: A, b: B, a2: A, b2: B): Boolean ==
    R == RawRecord(left: A, right: B)
    import from R
    construct(x: A, y: B): R == [x, y]
    identity(r: R): R == r
    r: R := identity construct(a, b)
    alias: R := r
    if r.left ~= a or r.right ~= b then return false
    alias.left := a2
    r.right := b2
    alias.left = a2 and alias.right = b2
if not rawRoundTrip(SingleInteger, DoubleFloat, 17, 1.5, 19, -2.5) then error "raw dynamic layout"
print << "B41.5a RAW RECORDS PASS" << newline

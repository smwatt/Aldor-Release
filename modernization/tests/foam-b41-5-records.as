#pile
#include "axllib.as"
import from SingleInteger, Boolean, DomainName, DoubleFloat
calls: SingleInteger := 0
types(): Tuple Type ==
    free calls: SingleInteger
    calls := calls+1
    (SingleInteger, String)
recordName(T: Tuple Type): DomainName == typeName(Record T)
print << recordName() << newline
print << recordName(SingleInteger) << newline
print << recordName(SingleInteger, String) << newline
print << typeName(Record types()) << newline
if calls ~= 1 then error "tuple argument evaluated more than once"
print << typeName(Record(Tuple SingleInteger)) << newline
print << typeName(Record(Record(value: SingleInteger))) << newline
print << typeName(Cross types()) << newline
print << typeName(Union types()) << newline
print << typeName(RawRecord types()) << newline
if calls ~= 4 then error "special tuple argument count"
-- Runtime-selected A/B drive the field representations and call boundaries.
roundTrip(A: BasicType, B: BasicType, a: A, b: B, a2: A, b2: B): Boolean ==
    R == Record(left: A, right: B)
    import from R
    construct(x: A, y: B): R == [x, y]
    identity(r: R): R == r
    r: R := identity construct(a, b)
    alias: R := r
    if r.left ~= a or r.right ~= b then return false
    alias.left := a2
    r.right := b2
    alias.left = a2 and alias.right = b2
if not roundTrip(SingleInteger, String, 17, "mixed", 19, "changed") then error "word references"
if not roundTrip(Boolean, DoubleFloat, true, 1.5, false, -2.5) then error "logical floating fields"
N == Record(value: SingleInteger)
import from N
if not roundTrip(N, SingleInteger, [42], -9, [99], 7) then error "nested record"
Named(T: Tuple Type): with
    marker: () -> SingleInteger
== add
    marker(): SingleInteger == 42
print << typeName(Named(SingleInteger, String)) << newline
if marker()$Named(SingleInteger, String) ~= 42 then error "tuple parameter domain"
print << "B41.5a RECORDS PASS" << newline

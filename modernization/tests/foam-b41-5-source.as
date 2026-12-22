#pile
#include "axllib.as"
import from SingleInteger, Boolean, Array SingleInteger

treeIter(n: SingleInteger): Generator SingleInteger == generate
    n < 1 => yield n
    for k in treeIter(n quo 2) repeat yield k
    yield n

s: SingleInteger := 0
for k in treeIter(10) repeat s := s+k
if s ~= 18 then error "B41.5 generator"
a: Array SingleInteger := new(4, 0)
a.2 := s
if a.2 ~= 18 then error "B41.5 array"
R == Record(left: SingleInteger, right: SingleInteger)
import from R
r: R := [a.2, 24]
r.left := r.left+1
if r.left+r.right ~= 43 then error "B41.5 record"
G == TrailingArray((SingleInteger), (SingleInteger))
import from G
g: G := trailing(2, (42), (0))
alias: G := g
g(1) := 17
alias(2) := 25
if g() ~= 42 or alias(1) ~= 17 or g(2) ~= 25 then error "B41.5 trailing array"
print << "B41.5 SOURCE PASS" << newline

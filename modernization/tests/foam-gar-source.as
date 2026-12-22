#include "axllib.as"
#pile
G == TrailingArray((SingleInteger), (SingleInteger))
import from G, SingleInteger

relay(a: G): G ==
        a(1) := 17
        a(2) := 25
        a

g: G := trailing(2, (42), (0))
g() := 42
r: G := relay(g)
g(1) := 31

if g() ~= 42 then 1 else if r(1) ~= 31 then 2 else if r(2) ~= 25 then 3 else 0

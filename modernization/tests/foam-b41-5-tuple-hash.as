#pile
#include "axllib.as"
import from SingleInteger
extend Record(T: Tuple Type): with
    marker: () -> SingleInteger
== add
    marker(): SingleInteger == 42
if marker()$Record() ~= 42 then error "zero tuple hash"
if marker()$Record(SingleInteger) ~= 42 then error "one tuple hash"
if marker()$Record(SingleInteger, String) ~= 42 then error "two tuple hash"
print << "TUPLE HASH PASS" << newline

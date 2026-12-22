-- Even single-word multiple results must not require raw(tuple) as one value.
#include "axllib"
raw(x:SingleInteger):SingleInteger == x;
box(x:SingleInteger):SingleInteger == x;
pair(x:SingleInteger):*(SingleInteger,SingleInteger) == (x,x);
(a:SingleInteger,b:SingleInteger) := pair(42);
if a~=42 or b~=42 then error "packed multiple results lost";
print << "PASS packed multiple results" << newline;

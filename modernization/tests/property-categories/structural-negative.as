#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger == x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger == x-y;
define Property(op:Op):Category == with;
Asserted: Property(f) == add;
Plain: with == add;
needsF(T:Property(f)):SingleInteger==42;
print << needsF(Plain) << newline;

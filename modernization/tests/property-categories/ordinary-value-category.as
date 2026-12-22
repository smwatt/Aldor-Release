#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
constant(op:Op):SingleInteger==42;
define C(n:SingleInteger):Category==with;
D:C(constant(f))==add;
print << (D has C(constant(g))) << newline;

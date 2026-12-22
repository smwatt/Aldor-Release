#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
D:P(f)==add; print << (D has P(f)) << newline;

#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
D:P(f)==add;
forward(op:Op,T:P(op)):SingleInteger==42;
print << forward(g,D) << newline;

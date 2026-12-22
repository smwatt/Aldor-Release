#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
Left:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;}
Right:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;}
define P(op:Op):Category==with;
D:P(plus$Left)==add;
needs(T:P(plus$Right)):SingleInteger==42;
print << needs(D) << newline;

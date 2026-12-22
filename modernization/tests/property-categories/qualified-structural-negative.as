#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
Left:with{plus:Op; leftToken:SingleInteger;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;leftToken:SingleInteger==1;}
Right:with{plus:Op; rightToken:SingleInteger;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;rightToken:SingleInteger==2;}
define P(op:Op):Category==with;
D:P(plus$Left)==add;
needs(T:P(plus$Right)):SingleInteger==42;
print << needs(D) << newline;

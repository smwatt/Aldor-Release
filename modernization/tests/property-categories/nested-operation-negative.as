#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
Left:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;}
Right:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;}
Factory(op:Op):Type==add;
define Wrap(T:Type):Category==with;
D:Wrap(Factory(plus$Left))==add;
needs(T:Wrap(Factory(plus$Right))):SingleInteger==42;
print << needs(D) << newline;

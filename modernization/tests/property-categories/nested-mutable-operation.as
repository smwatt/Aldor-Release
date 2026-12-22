#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
op:Op:=f;
Factory(operation:Op):Type==add;
define Wrap(T:Type):Category==with;
Bad:Wrap(Factory(op))==add;

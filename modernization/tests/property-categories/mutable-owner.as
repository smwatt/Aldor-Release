#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
define Ops:Category==with {plus:Op;}
Left:Ops==add {plus(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;}
owner:Ops:=Left;
Bad:P(plus$owner)==add;

#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
D:P(f)==add;
Plain:with==add;
Left:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;}
Right:with{plus:Op;}==add{plus(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;}
L:P(plus$Left)==add;

forward(op:Op,T:P(op)):SingleInteger==42;

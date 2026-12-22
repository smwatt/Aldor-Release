#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger==x-y;
define P(op:Op):Category==with;
flag:Boolean:=true; op:Op==if flag then f else g; Bad:P(op)==add;

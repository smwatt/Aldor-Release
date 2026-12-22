#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger==x+y;
define P(op:Op):Category==with;
define HasDefault(op:Op):Category==P(op) with {
 apply:(SingleInteger,SingleInteger)->SingleInteger;
 default apply(x:SingleInteger,y:SingleInteger):SingleInteger==op(x,y);
}
D:HasDefault(f)==add;
needs(T:P(f)):SingleInteger==42;
check(ok:Boolean):()==if not ok then error "default property";
check(apply(20,22)$D=42);
check(needs(D)=42);
print << "PASS property category default 2" << newline;

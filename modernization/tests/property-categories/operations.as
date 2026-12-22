#include "axllib"
import from SingleInteger;
Op ==> (SingleInteger,SingleInteger)->SingleInteger;
f(x:SingleInteger,y:SingleInteger):SingleInteger == x+y;
g(x:SingleInteger,y:SingleInteger):SingleInteger == x-y;
Apply(op:Op): with {value:SingleInteger;} == add {value:SingleInteger == op(20,22);}
define Property(op:Op):Category == with;
Asserted: Property(f) with {value:SingleInteger;} == add {value:SingleInteger==42;}
check(ok:Boolean):() == if not ok then error "operation arguments";
check(value$Apply(f)=42);
check(value$Apply(g)=-2);
check(Asserted has Property(f));
print << "PASS operation arguments 3" << newline;

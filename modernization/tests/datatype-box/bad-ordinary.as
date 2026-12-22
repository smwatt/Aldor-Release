#include "axllib"
#library V "boxvalue.ao"
import from V;
id(T:Type,x:T):T==x;
bad(x:BoxValue):BoxValue==id(BoxValue,x);

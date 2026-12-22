#include "axllib"
#library Provider "provider.ao"
import from Provider,SingleInteger;
f := factory SingleInteger;
(a,b):=f(17,42);
if a ~= 42 or b ~= 17 then error "callback mismatch";
print << "Callback PASS=2 FAIL=0" << newline;

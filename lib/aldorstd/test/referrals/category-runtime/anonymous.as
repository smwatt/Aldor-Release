#include "axllib"
import from SingleInteger;
check(ok:Boolean):()=={if not ok then error "Category runtime marker failure";}
define A:Category==with{a:%->SingleInteger;}
define B:Category==with{b:%->SingleInteger;}
define Marker(C:Category):Category==with{marker:SingleInteger;}
D:Marker(with{a:%->SingleInteger;})==add{marker:SingleInteger==7;}
check(D has Marker(with{a:%->SingleInteger;}));
check(not(D has Marker(B)));
print << "PASS" << newline;

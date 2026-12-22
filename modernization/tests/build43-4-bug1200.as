#include "bug1200.as"
import from Boolean, ChildDomain;
x: ChildDomain := true pretend ChildDomain;
y: ChildDomain := false pretend ChildDomain;
assert(not (Negate(x) pretend Boolean));
assert(Negate(y) pretend Boolean);
assert(not (negate(x) pretend Boolean));
assert(negate(y) pretend Boolean);

#include "default9.as"



macro SI == SingleInteger;
TestRing: DynamicRingCategory with { coerce: SI -> %; } == SI add {
    Rep == SI;
    roughZero?(x:%): Boolean == zero? rep x;
    reduce(x:%):% == x;
    roughExquo(x:%,y:%):% == per(rep x quo rep y);
    one?(x:%):Boolean == rep x = 1;
    coerce(x:SI):% == per x;
    recip(x:%):Union(element:%,failed:Enumeration(failed)) == {
        one? x => [x];
        [failed];
    }
}
r(x:SI):TestRing == coerce(x)$TestRing;
import from TestRing, SI, Integer;
assert(roughEqual?(r(1),r(1)));
assert(not roughEqual?(r(1),r(2)));
assert(power(r(2),10@Integer) = r(1024));
assert((3@Integer) * r(7) = r(21));
assert((4@SI) * r(8) = r(32));

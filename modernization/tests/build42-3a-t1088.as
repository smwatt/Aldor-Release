#include "t1088.as"

import from Integer, SingleInteger, Foo Integer;
f: (Integer,SingleInteger) -> Integer := foo(10@Integer,3@SingleInteger);
for i:Integer in -15..15 repeat {
    for j:SingleInteger in 0..2 repeat {
        z := f(i,j);
        assert(z mod 10 = i mod 10);
        assert(z mod 3 = (j::Integer) mod 3);
    }
}

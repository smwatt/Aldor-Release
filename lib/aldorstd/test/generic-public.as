-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
GI == Generic(Integer);
GG == Generic(GI);
R == Record(left: Integer, right: Integer);
GR == Generic(R);
GF == Generic(Integer -> Integer);
import from Integer, GI, GG, R, GR, GF, Array(GI), Index, Nat, Boolean;
import { StoForceGC: () -> (); } from Builtin;
checks: Integer := 0;
check(b: Boolean): () == { free checks; assert(b); checks := checks + 1; }
x: Integer == 123456789012345678901234567890;
y: GI == coerce x;
check(retract(y) = x);
z: GG == coerce y;
check(retract(retract(z)@GI) = x);
a := new(1)$Array(GI);
set!(a, coerce(0)$Index, y);
check(retract(elt(a, coerce(0)$Index)) = x);
r: R := [x, 7];
g: GR == coerce r;
s: R := retract g;
s.right := 9;
check(r.right = 9);
f: Integer -> Integer == (n: Integer): Integer +-> n + r.right;
h: GF == coerce f;
back: Integer -> Integer := retract h;
check(back(1) = 10);
cycle: Integer := 0;
while cycle < 3 repeat {
    StoForceGC();
    check(retract(elt(a, coerce(0)$Index)) = x);
    check(back(1) = 10);
    check((retract(g)@R).left = x);
    cycle := cycle + 1;
}
import from TextWriter, String, Character;
print << "GENERIC-PUBLIC PASS " << checks << newline;

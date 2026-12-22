-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library GenericProvider "generic.ao"
#library WideProvider "provider.ao"
#library AccessProvider "access.ao"
import from WideProvider, AccessProvider, Int128;
macro Adapt == Generic$GenericProvider;
W == Adapt(Int128);
O == Adapt(Integer);
A == DataAccess(Int128);
import from W, O, Adapt(W), List(W), Integer;
import {
    Int128__MaxVal: () -> Int128$MachineNew;
    Int128__MinVal: () -> Int128$MachineNew;
    StoForceGC: () -> ();
} from Builtin;
hi: Int128 == fromRaw(Int128__MaxVal());
lo: Int128 == fromRaw(Int128__MinVal());
x: W == coerce hi;
y: Adapt(W) == coerce x;
assert(retract(x) = hi);
assert(retract(retract(y)@W) = hi);
assert(pass(hi)$A = hi);
assert(obtain(((): Int128 +-> lo))$A = lo);
ordinary: Integer == 123456789012345678901234567890;
transported: O == coerce ordinary;
assert(retract(transported) = ordinary);
values: List(W) == [x];
saved(): Int128 == retract(first values);
StoForceGC(); assert(saved() = hi);
StoForceGC(); assert(saved() = hi);
StoForceGC(); assert(saved() = hi);
R == Record(left: Integer, right: Integer);
GR == Adapt(R);
GF == Adapt(Integer -> Integer);
import from R, GR, GF;
r: R := [ordinary, 7];
rg: GR := coerce r;
rr: R := retract rg;
rr.left := ordinary + 1;
assert(r.left = ordinary + 1);
inc: Integer -> Integer == (n: Integer): Integer +-> n + 1;
fg: GF := coerce inc;
recovered: Integer -> Integer := retract fg;
assert(recovered(ordinary) = ordinary + 1);
StoForceGC();
assert(retract(rg).left = ordinary + 1);
assert(recovered(ordinary) = ordinary + 1);
import from TextWriter, String, Character;
print << "GENERIC-HOSTED PASS" << newline;

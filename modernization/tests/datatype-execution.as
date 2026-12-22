-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library Provider "provider.ao"
import from Provider, Int128;
acceptDataType(T: DataType): Boolean == true;
assert acceptDataType(Integer);
import {
        Int128__MaxVal: () -> Int128$MachineNew;
        Int128__MinVal: () -> Int128$MachineNew;
} from Builtin;

-- Global storage initialization must use the derived scalar carrier too.
hi: Int128 == fromRaw(Int128__MaxVal());
lo: Int128 == fromRaw(Int128__MinVal());
identity(x: Int128): Int128 == x;
apply(f: Int128 -> Int128, x: Int128): Int128 == f x;
assert(hi + one() = lo);
assert(-hi - one() = lo);
assert(lo < hi);
assert(apply(identity, hi) = hi);
(q, r) := divide(hi, one() + one());
assert(q * (one() + one()) + r = hi);
import from TextWriter, String, Character;
print << "DATATYPE-CONTROL PASS" << newline;

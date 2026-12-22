-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"

-- Independent captured-layout domain: no Generic implementation or Builtin.
DataAccess(T: DataType): with {
    pass: T -> T;
    obtain: (() -> T) -> T;
    middle: (T, T, T) -> T;
} == add {
    pass(x: T): T == x;
    obtain(f: () -> T): T == f();
    middle(a: T, b: T, c: T): T == b;
}

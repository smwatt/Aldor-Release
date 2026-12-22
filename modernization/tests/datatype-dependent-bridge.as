-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
forward(f: (U: DataType, y: U) -> U, T: DataType, x: T): T == f(T,x);
nested(f: (U: DataType, y: U) -> U, T: DataType, x: T): T == {
        v: T := f(T,x);
        f(T,v);
}

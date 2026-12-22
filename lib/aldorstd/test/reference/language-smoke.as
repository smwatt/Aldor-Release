#include "axllib"

-- Small executable examples for the repository language skill.
define Doubler: Category == with {
    coerce: SingleInteger -> %;
    value: % -> SingleInteger;
    twice: % -> SingleInteger;
    default twice(x: %): SingleInteger == {
        import from SingleInteger;
        value(x) + value(x);
    }
}
Wrapped: Doubler == add {
    Rep == SingleInteger;
    coerce(x: SingleInteger): % == per x;
    value(x: %): SingleInteger == rep x;
}
Holder(T: Type): with {
    box: T -> %;
    unbox: % -> T;
    if T has BasicType then =: (%, %) -> Boolean;
} == add {
    Rep == Record(item: T);
    import from Rep;
    box(x: T): % == per [x];
    unbox(x: %): T == (rep x).item;
    if T has BasicType then {
        import from T;
        (a: %) = (b: %): Boolean == unbox(a) = unbox(b);
    }
}
identity(T: Type, x: T): T == x;
pair(x: SingleInteger): (SingleInteger, SingleInteger) == (x, x);

import from SingleInteger, Boolean, Wrapped, Array SingleInteger, Integer;
check(ok: Boolean): () == if not ok then error "language smoke";
check(twice(21::Wrapped) = 42);
check(value(7::Wrapped) = 7);
check(identity(SingleInteger, 9) = 9);
import from Holder SingleInteger;
check(box(3) = box(3));
a: Array SingleInteger := new(2, 0);
b := a;
b.1 := 42;
check(a.1 = 42);
(x, y) := pair 21;
check(x + y = 42);
big: Integer := 12345678901234567890;
check(big > 0@Integer);
print << "PASS language: 7 checks; FAIL 0; SKIP 0" << newline;

---- closed-range.as: Immutable closed native bounds with unit step.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

ClosedRange: Join(EqualityType, LinearAggregateType Int) with {
    ..: (Int, Int) -> %;
        ++: Includes both endpoints in ascending order. Descending bounds are
        ++  empty; their endpoints are retained. The step is always one.
    low: % -> Int;
    high: % -> Int;
    empty?: % -> Bool;
    contains?: (%, Int) -> Bool;
    length: % -> Natural;
        ++: Exact count, including intervals whose length is larger than Nat.
} == add {
    Rep == Record(lower: Int, upper: Int);
    import from Rep, Int, Integer, Natural;

    (a: Int) .. (b: Int): % == per [a, b];
    low(r: %): Int == rep(r).lower;
    high(r: %): Int == rep(r).upper;
    empty?(r: %): Bool == low(r) > high(r);
    contains?(r: %, i: Int): Bool == low(r) <= i and i <= high(r);
    (r: %) = (s: %): Bool == low(r) = low(s) and high(r) = high(s);
    length(r: %): Natural == {
        empty? r => 0;
        n: Integer := coerce(high r) - coerce(low r) + 1;
        coerce n;
    }
    generator(r: %): Generator Int == generate {
        if not empty? r then {
            i := low r;
            repeat {
                yield i;
                if i = high r then break;
                i := i + 1;
            }
        }
    }
}

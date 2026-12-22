---- closed-total-order.as: Two new endpoints around an existing total order.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

ClosedTotalOrder(T: TotallyOrderedType): ClosedTotalOrderType with {
    coerce: T -> %;
        ++: Injects an original value between the two new endpoints.
    retract: % -> Partial T;
        ++: Undefined at either adjoined endpoint.
} == add {
    -- Use existing managed records and Partial; no new tagging mechanism.
    Rep == Record(position: SingleInteger, value: Partial T);
    import from Rep, SingleInteger, Partial T, T;

    min: % == per [0, undefined];
    max: % == per [2, undefined];
    coerce(x: T): % == per [1, coerce(x)@Partial(T)];
    retract(x: %): Partial T == rep(x).value;

    (x: %) = (y: %): Bool == {
        rep(x).position ~= rep(y).position => false;
        rep(x).position ~= 1 => true;
        retract(rep(x).value) = retract(rep(y).value);
    }
    (x: %) <= (y: %): Bool == {
        rep(x).position < rep(y).position => true;
        rep(x).position > rep(y).position => false;
        rep(x).position ~= 1 => true;
        retract(rep(x).value) <= retract(rep(y).value);
    }
}

---- pair.as: Immutable persistent pairs, distinct from Cross transport.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "axllib"

Pair(T: Type, U: Type): with {
    pair: (T, U) -> %;
    first: % -> T;
    second: % -> U;
    explode: % -> (T, U);
} == add {
    -- Ordinary compiler-managed record; no new tagging or generic adaptation.
    Rep == Record(fst: T, snd: U);
    import from Rep;
    pair(x: T, y: U): % == per [x, y];
    first(p: %): T == rep(p).fst;
    second(p: %): U == rep(p).snd;
    explode(p: %): (T, U) == (first p, second p);
}

---- persistent-list.as: Immutable lists with persistent shared tails.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

NewList(T: Type): LinearAggregateType T with {
    empty: %;
    empty?: % -> Bool;
    cons: (T, %) -> %;
        ++: Prepends an element and shares the existing immutable tail.
    head: % -> T;
    tail: % -> %;
        ++: Head and tail error for an empty list.
} == add {
    -- Ordinary Type implementation with existing Partial and Pair. REP1 owns
    -- compact representation work; no new tag or generic-adaptation protocol.
    Node == Pair(T, %);
    Rep == Partial Node;
    import from Rep, Node;

    empty: % == per undefined;
    empty?(xs: %): Bool == not defined? rep xs;
    cons(x: T, xs: %): % == per (coerce(pair(x, xs))@Rep);
    head(xs: %): T == {
        empty? xs => error "List: head of empty list";
        first retract rep xs;
    }
    tail(xs: %): % == {
        empty? xs => error "List: tail of empty list";
        second retract rep xs;
    }
    generator(xs: %): Generator T == generate {
        cursor := xs;
        while not empty? cursor repeat {
            yield head cursor;
            cursor := tail cursor;
        }
    }
}

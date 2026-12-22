---- span.as: library FixedInteger "fixed-integer.ao".
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#library FixedInteger "fixed-integer.ao"
#library IndexDigit "index-digit.ao"
#library NewArrayLib "new-array.ao"
#library AggregateTypes "aggregate-types.ao"
import from FixedInteger, IndexDigit, NewArrayLib, AggregateTypes;

-- Shared descriptor representation and operations, not a public category.
-- Descriptors have no exported field mutation. Equal layouts permit the
-- one-way RW -> read-only representation conversion without allocation.
#include "aldorstd-internal/span-rep.as"
SpanRep ==> StorageSpanRep(T);
SpanInterface ==> {
    span: NewArray(T) -> %;
    span: (NewArray(T), Index, Index) -> %;
    start: % -> Index;
    limit: % -> Index;
    length: % -> Nat;
    elt: (%, Index) -> T;
    subspan: (%, Index, Index) -> %;
}
SpanBody ==> {
    Rep == SpanRep;
    import from Rep, Index, Nat, Boolean, NewArray(T);
    inline from Index, Nat, NewArray(T);
    span(a: NewArray(T)): % == per [a, 0, (length(a)::Index)];
    span(a: NewArray(T), first: Index, last: Index): % == {
        if first > last or coerce(last)$Index > length(a) then
            error "span: invalid bounds";
        per [a, first, last];
    }
    start(s: %): Index == (rep s).first;
    limit(s: %): Index == (rep s).last;
    length(s: %): Nat == coerce(limit s)$Index - coerce(start s)$Index;
    generator(s: %): Generator T == generate {
        i := start s;
        last := limit s;
        while i < last repeat {
            yield elt(s, i);
            i := next i;
        }
    }
    -- Access is unchecked: start(s) <= i < limit(s), initialized element.
    elt(s: %, i: Index): T == elt((rep s).data, i);
    subspan(s: %, first: Index, last: Index): % == {
        if first < start s or first > last or last > limit s then
            error "subspan: invalid bounds";
        per [(rep s).data, first, last];
    }
}

Span(T: Type): LinearAggregateType(T) with SpanInterface == add SpanBody;

SpanRW(T: Type): LinearAggregateType(T) with {
    SpanInterface;
    set!: (%, Index, T) -> T;
    coerce: % -> Span(T);
} == add {
    SpanBody;
    set!(s: %, i: Index, x: T): T == set!((rep s).data, i, x);
    coerce(s: %): Span(T) == s pretend Span(T);
}

DigitSpan == Span(Digit);
DigitSpanRW == SpanRW(Digit);

---- foundation-types.as: Fundamental equality, order and construction contracts.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "axllib"
#library FoundationNames "foundation-names.ao"
#library IntegerValues "new-integer.ao"
import from FoundationNames, IntegerValues;
macro Natural == NewNatural;

define EqualityType: Category
== with {
    =: (%, %) -> Bool;
    ~=: (%, %) -> Bool;
    default {
        (x: %) ~= (y: %): Bool == not (x = y);
    }
}

define PartiallyOrderedType: Category
== EqualityType with {
    <=: (%, %) -> Bool;
        ++: Reflexive, antisymmetric and transitive order.
}

define TotallyOrderedType: Category
== PartiallyOrderedType with {
    <: (%, %) -> Bool;
    >: (%, %) -> Bool;
    >=: (%, %) -> Bool;
    default {
        (x: %) < (y: %): Bool == x <= y and x ~= y;
        (x: %) > (y: %): Bool == y < x;
        (x: %) >= (y: %): Bool == y <= x;
    }
}

define ClosedTotalOrderType: Category
== TotallyOrderedType with {
    min: %;
    max: %;
        ++: Least and greatest elements, respectively.
}

define FiniteType: Category
== with {
    cardinality: Natural;
    generator: () -> Generator %;
        ++: Enumerates each distinct value exactly once.
}

define BuilderType(T: Type): Category
== with {
    build!: % -> T;
        ++: Publishes an immutable value and empties the builder. Published
        ++  storage must not remain writable through this or another builder.
    clear!: % -> ();
        ++: Empties the builder; backing storage need not be retained.
}

-- Preserve the existing nominal Partial and its non-idempotent representation.
-- REP1 owns representation improvements; these are ordinary source aliases.
extend Partial(T: DataType): with {
    undefined: %;
    defined?: % -> Bool;
} == add {
    undefined: % == failed;
    defined?(x: %): Bool == not failed? x;
}

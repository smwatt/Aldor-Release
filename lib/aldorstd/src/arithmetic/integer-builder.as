---- integer-builder.as: Reusable mutable construction of immutable Integers.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldorstd"

define IntegerBuilderType: Category
== BuilderType(NewInteger) with {
    new: NewInteger -> %;
    add!: (%, NewInteger) -> ();
    sub!: (%, NewInteger) -> ();
        ++: Empty Integer builders accumulate from zero and can be reused
        ++  immediately. Existing immutable Integer arithmetic is reused.
}

StdIntegerBuilder: IntegerBuilderType
== add {
    Rep == Record(value: NewInteger);
    import from Rep, NewInteger;

    new(x: NewInteger): % == per [x];
    clear!(b: %): () == { rep(b).value := 0; }
    build!(b: %): NewInteger == {
        x := rep(b).value;
        clear! b;
        x;
    }
    add!(b: %, x: NewInteger): () == { rep(b).value := rep(b).value + x; }
    sub!(b: %, x: NewInteger): () == { rep(b).value := rep(b).value - x; }
}

extend NewInteger: with {
    Builder: IntegerBuilderType;
} == NewInteger add {
    Builder: IntegerBuilderType == StdIntegerBuilder;
}

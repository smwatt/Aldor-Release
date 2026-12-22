---- aggregate-types.as: Ordered traversal without storage requirements.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "axllib"

define LinearAggregateType(T: Type): Category
== with {
    generator: % -> Generator T;
        ++: Visits elements in the collection's specified order, subject to
        ++  its ordinary initialization/access preconditions. This requires
        ++  neither length, random access, mutability nor contiguous storage.
}

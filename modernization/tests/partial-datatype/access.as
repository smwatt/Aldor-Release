-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library PC "partial.ao"
store(T: DataType, x: T): (Partial$PC)(T) == {
    import from (Partial$PC)(T);
    coerce x;
}
fetch(T: DataType, p: (Partial$PC)(T)): T == {
    import from (Partial$PC)(T);
    retract p;
}

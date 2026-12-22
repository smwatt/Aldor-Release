---- builder-actions.as: Mathematical membership of Std's Integer builder.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"

extend StdIntegerBuilder: ModuleBuilder(Integer, Integer)
== StdIntegerBuilder add {
    import from Integer;
    addMultiple!(b: %, r: Integer, x: Integer): () == add!(b, r * x);
}

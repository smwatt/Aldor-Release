---- generic-values.as: Explicit typed transport of natural data values.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "axllib"

+++ Adapt a natural data representation to the ordinary Type convention.
+++ Extraction is total for a value of this typed adaptation.
Generic(T: DataType): with {
    coerce: T -> %;
    retract: % -> T;
} == add {
    Rep == Word$MachineNew;
    import {
        Data__Adapt: T -> Rep;
        Data__Extract: Rep -> T;
    } from Builtin;

    coerce(x: T): % == per Data__Adapt(x);
    retract(x: %): T == Data__Extract(rep x);
}

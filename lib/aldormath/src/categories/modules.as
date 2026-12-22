---- modules.as: Left and right actions and mathematical builders.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath-internal"
#library Algebra "algebra.ao"
import from Algebra;

define LeftModule(R: Ring): Category
== AbelianGroup with {
    *: (R, %) -> %;
}

define RightModule(R: Ring): Category
== AbelianGroup with {
    *: (%, R) -> %;
}

define Bimodule(R: Ring, S: Ring): Category
== Join(LeftModule(R), RightModule(S));
    ++: Left and right actions commute: $(r*x)*s=r*(x*s)$.

define AbelianGroupBuilder(T: AbelianGroup): Category
== (BuilderType(T)$AldorStd) with {
    add!: (%, T) -> ();
    sub!: (%, T) -> ();
}

define ModuleBuilder(R: Ring, T: LeftModule R): Category
== AbelianGroupBuilder(T) with {
    addMultiple!: (%, R, T) -> ();
}

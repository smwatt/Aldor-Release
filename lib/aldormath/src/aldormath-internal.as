---- aldormath-internal.as: Private AldorMath build and library imports.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Select bootstrap values without importing the historical algebra categories.
#assert AssertConfig
#assert LibraryLanguage
#assert AllMacros
#include "axllib"
#library AxlLib "axllib"
#library AldorStd "aldorstd"
import from AldorStd;
inline from AldorStd;
macro {
#if AldorMathPublic
#else
    Integer == NewInteger;
    Natural == NewNatural;
#endif
    Array == NewArray;
    List == NewList;

}
import {
    Tuple: (T: Type) -> Type;
    SingleInteger: Type;
    String: Type;
    Partial: (T: Type) -> Type;
    Generator: (T: Type) -> Type;
} from AxlLib;
local error == error$AxlLib;
import from Bool;
import { string: Literal -> %; } from String;

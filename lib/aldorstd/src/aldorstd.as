---- aldorstd.as: AldorStd AS1: explicit selection, with the existing AxlLib
---- bootstrap.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- AldorStd AS1: explicit selection, with the existing AxlLib bootstrap.
#include "axllib"
#library AldorStd "aldorstd"
import from AldorStd;
inline from AldorStd;
-- Aliases retain the actual validated nominal domains. Internal implementation
-- names remain importable for diagnostics; they are not permanent public API.
macro Integer == NewInteger;
macro Natural == NewNatural;
macro Array == NewArray;
macro List == NewList;
-- Constructor spelling only: no extra parameterized-domain indirection.
macro SpanWr == SpanRW;
-- Int/Nat are the full native domains exported by fixed-integer. Their
-- primitive identities remain IntW/NatW; legacy SInt/SNat are independent.

---- ntt.as: library Algorithms "arithmetic-algorithms.ao".
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#include "aldorstd-internal/storage.as"
#include "aldorstd-internal/span-rep.as"
#library Algorithms "arithmetic-algorithms.ao"
#library Mod "modular.ao"
#library FieldCode "ntt-field.ao"
#library DA "digit-arithmetic.ao"
import from Algorithms,Mod,DA,FieldCode,SingleInteger;
#include "aldorstd-internal/ntt-kernel.as"

-- Measured large-product configuration: full64 Montgomery residues; caller-owned roots and paired DIF/DIT.
-- Integer/Natural own the independently measured public selection policy.
-- Precomputed p=27*2^59+1 and the exact-order root are independently certified.
NTTMultiplication:NTTInterface==NTTBody(FFTPrime,(7450580596923828125@SingleInteger pretend Nat),59);

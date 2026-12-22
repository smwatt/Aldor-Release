---- ntt-field.as: Static configuration of the shared generic modular
---- formulas.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Static configuration of the shared generic modular formulas.
#include "axllib"
#include "aldorstd-internal/storage.as"
#library Mod "modular.ao"
import from Mod,SingleInteger;
import {NatW__MaxVal:()->NatW$MachineNew;
        NatW__Sub:(NatW$MachineNew,NatW$MachineNew)->NatW$MachineNew;} from Builtin;
#include "aldorstd-internal/modular-body.as"
-- p=15564440312192434177; -p^-1 mod 2^64=15564440312192434175;
-- 2^128 mod p=3501465310287461188. Independently certified by field_parameters.py.
-- Expose constant configuration data to the shared generic arithmetic so its
-- inner loops need no lazy environment lookup or readiness check.
FFTPrime:ModularArithmetic==ModConfiguredBody(false,true,
 (NatW__Sub(NatW__MaxVal(),2882303761517117438@SingleInteger pretend NatW$MachineNew) pretend Nat),
 (64@SingleInteger pretend Nat),true,
 (NatW__Sub(NatW__MaxVal(),2882303761517117440@SingleInteger pretend NatW$MachineNew) pretend Nat),
 (3501465310287461188@SingleInteger pretend Nat));

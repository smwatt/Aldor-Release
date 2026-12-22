-- B41.7a compile-time portable provider selection. Reuse the actual Aldor
-- integer domain rather than introducing a forwarding domain and its lookups.
#include "axllib"
import from MachineNew;
-- The companion .inc binds HostInteger directly to MiniBigInt. Aldor macros
-- are source interfaces, whereas the two capability constants serialize in AO.
providerNative?(): Bool == {import {BoolFalse: () -> Bool;} from Builtin;BoolFalse();}
providerGmp?(): Bool == {import {BoolFalse: () -> Bool;} from Builtin;BoolFalse();}

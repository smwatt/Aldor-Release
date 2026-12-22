-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library VP "vprovider.ao"
import from VP, SelfValue, Boolean;
import { Int128__EQ: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew;
         Int128__MaxVal: () -> Int128$MachineNew; } from Builtin;
import { test: Bool$MachineNew -> Boolean; } from MachineNew;
assert(test(Int128__EQ(raw(value$SelfValue), Int128__MaxVal()) pretend Bool$MachineNew));
import from TextWriter, String, Character;
print << "DOMAIN-CONSTANT PASS" << newline;

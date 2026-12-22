-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
-- A symbolic typed export must not be replaced by its internal buffered body.
#include "aldorstd"
G == Generic(Integer);
import from Integer, G, Array(G), Index, Nat, Boolean;
a := new(1)$Array(G);
set!(a, coerce(0)$Index, coerce(123456789012345678901234567890)@G);
assert(retract(elt(a, coerce(0)$Index)) = 123456789012345678901234567890);
import from TextWriter, String, Character;
print << "GENERIC-ENTRY PASS 1" << newline;

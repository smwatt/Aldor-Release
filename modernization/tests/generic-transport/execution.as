-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library GenericProvider "generic.ao"
#library WideProvider "wide.ao"
#library ClientProvider "client.ao"
#library AccessClient "acclient.ao"
#library PartialClient "gpartial.ao"
#library ReferenceClient "rclient.ao"
import from WideProvider, ClientProvider, AccessClient, PartialClient, ReferenceClient, Int128;
macro Adapt == Generic$GenericProvider;
import {
    Int128__MaxVal: () -> Int128$MachineNew;
    Int128__MinVal: () -> Int128$MachineNew;
} from Builtin;
hi: Int128 == fromRaw(Int128__MaxVal());
lo: Int128 == fromRaw(Int128__MinVal());
assert(accessWide(hi) = hi);
assert(resultWide(lo) = lo);
assert(partialWide(hi) = hi);
assert(partialEmpty());
recordControl();
assert(wideRound(hi) = hi);
assert(wideNested(lo) = lo);
saved := wideStored(hi);
assert(saved() = hi);
import from TextWriter, String, Character;
print << "GENERIC-CONTROL PASS" << newline;

-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library New "machine-new.ao"
import from New;

-- Use the freshly generated bootstrap domain, not an installed old descriptor.
makeIdentity(T: DataType): T -> T == (x: T): T +-> x;
f: (Int128$MachineNew) -> (Int128$MachineNew) == makeIdentity(Int128$MachineNew);
machineEcho(x: Int128$MachineNew): Int128$MachineNew == f x;
bytef: (Int8$MachineNew) -> (Int8$MachineNew) == makeIdentity(Int8$MachineNew);
machineByteEcho(x: Int8$MachineNew): Int8$MachineNew == bytef x;

import from TextWriter, String, Character;
print << "FRESH MACHINE PASS" << newline;

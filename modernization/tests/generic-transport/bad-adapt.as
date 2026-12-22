#include "axllib"
import { Data__Adapt: (Integer, Integer) -> Word$MachineNew; } from Builtin;
bad(x: Integer): Word$MachineNew == Data__Adapt(x, x);

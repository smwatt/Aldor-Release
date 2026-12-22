-- The inherited generic-Int32 inliner failure also affects ordinary identity.
-- This transport control retains an actual separate-call boundary.
#pile

#include "axllib"
#library Singleton "singleton-provider.ao"
#library Raw "singleton-raw.ao"
import from Singleton, Raw, MachineNew, Boolean

raw32: Int32 := 1$MachineNew
same32: Int32 := genericUnlift(Int32, genericLift(Int32, raw32))
not sameRaw32(same32, raw32) => error "Generic singleton Int32 failure"
print << "Singleton narrow PASS=1 FAIL=0 SKIP=0" << newline

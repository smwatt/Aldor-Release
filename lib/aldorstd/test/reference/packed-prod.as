-- A true separately compiled packed boundary; no user-domain carrier.
#include "axllib"
import from SingleInteger;
macro R == Nat128$MachineNew;
import {
 Nat128__One: () -> R; Nat128__Add: (R,R) -> R;
 Nat128__Mul2n: (R,Nat64$MachineNew) -> R;
 Nat64ToNat128: Nat64$MachineNew -> R;
} from Builtin;
raw(x:R):R == x;
box(x:R):R == x;
value128():* R == Nat128__Add(Nat128__Mul2n(Nat128__One(),80 pretend Nat64$MachineNew),Nat64ToNat128(4660 pretend Nat64$MachineNew));
bump128(x:R):* R == Nat128__Add(x,Nat128__One());

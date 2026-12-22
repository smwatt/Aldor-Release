#include "axllib"
import from SingleInteger;
#library Producer "packed-prod.ao"
import from Producer;
macro R == Nat128$MachineNew;
import {
 Nat128__One: () -> R; Nat128__Add: (R,R) -> R;
 Nat128__Mul2n: (R,Nat64$MachineNew) -> R;
 Nat64ToNat128: Nat64$MachineNew -> R;
 Nat128__EQ: (R,R) -> Bits1$MachineNew;
} from Builtin;
x:R := value128();
y:R := x;
y := bump128(y);
expected:R := Nat128__Add(Nat128__Mul2n(Nat128__One(),80 pretend Nat64$MachineNew),Nat64ToNat128(4660 pretend Nat64$MachineNew));
if not (Nat128__EQ(x,expected) pretend Boolean) then error "packed original lost";
expected := Nat128__Add(expected,Nat128__One());
if not (Nat128__EQ(y,expected) pretend Boolean) then error "packed increment lost";
x := y;
if not (Nat128__EQ(x,expected) pretend Boolean) then error "packed assignment lost";
print << "PASS packed separate: 3 checks" << newline;

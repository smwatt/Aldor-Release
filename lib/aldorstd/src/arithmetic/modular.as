---- modular.as: Aldor support for modular.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

#include "axllib"
#include "aldorstd-internal/storage.as"

+++ Modular values have an opaque ordinary native-word carrier.
+++ The scalar constructors require an odd prime 3<=p<2^bits, bits=32 or 64. Primality and
+++ transform roots are independently verified configuration data, not searched
+++ during arithmetic. Encoded values may be ordinary or Montgomery residues.
ModularArithmetic:Category==with {
 modulus:Nat;
 encode:(value:Nat)->%; decode:(value:%)->Nat;
 0:%;1:%;
 +:(x:%,y:%)->%; -:(x:%,y:%)->%; *:(x:%,y:%)->%;
 +++ Nonnegative integral power, with x^0=1.
 power:(x:%,exponent:Nat)->%;
 +++ Multiplicative inverse. Require x a unit (nonzero for prime fields).
 inverse:(x:%)->%;
}

#include "aldorstd-internal/modular-body.as"

OrdinaryResidues(prime:Nat,width:Nat):ModularArithmetic==ModBody(false,false,prime,width);
BarrettResidues(prime:Nat,width:Nat):ModularArithmetic==ModBody(true,false,prime,width);
MontgomeryResidues(prime:Nat,width:Nat):ModularArithmetic==ModBody(false,true,prime,width);

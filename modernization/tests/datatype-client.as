-- Copyright (C) 2026 Stephen M. Watt.
-- See legal/LICENSE in the Aldor distribution for licensing terms.
#include "axllib"
#library Provider "provider.ao"
import from Provider;
#library AliasShim "alias-shim.ao"
import from AliasShim;
#library Ordinary "ordinary.ao"
import from Ordinary;
import from Int128;

add128(x: Int128, y: Int128): Int128 == x + y;
sub128(x: Int128, y: Int128): Int128 == x - y;
mul128(x: Int128, y: Int128): Int128 == x * y;
neg128(x: Int128): Int128 == -x;
eq128(x: Int128, y: Int128): Boolean == x = y;
lt128(x: Int128, y: Int128): Boolean == x < y;
le128(x: Int128, y: Int128): Boolean == x <= y;
quo128(x: Int128, y: Int128): Int128 == quotient(x, y);
rem128(x: Int128, y: Int128): Int128 == remainder(x, y);
div128(x: Int128, y: Int128): (Int128, Int128) == divide(x, y);
arithmetic128(x: Int128, y: Int128): Int128 == (x + y) * (x - y);
identity128(x: Int128): Int128 == x;
apply128(f: Int128 -> Int128, x: Int128): Int128 == f x;
assignment128(x: Int128, y: Int128): Int128 == {
        local z: Int128 := x;
        z := z + y;
        z := z - y;
        z;
}

-- Foreign C keeps its typed platform ABI, distinct from internal transport.
import { datatypeC: (Int128, Int128) -> Int128; } from Foreign C;
foreign128(x: Int128, y: Int128): Int128 == datatypeC(x, y);

mixed128(x: Int128, n: Integer, b: Boolean): Int128 == {
        import from Integer;
        if n = 123 and b then x else -x;
}
mixedResults(x: Int128, n: Integer, b: Boolean): (Int128, Integer, Boolean) ==
        (x, n, b);

makeAdder128(x: Int128): (Int128 -> Int128) == (y: Int128): Int128 +-> x + y;
integerControl(): Integer == 123;
trueControl(): Boolean == true;
falseControl(): Boolean == false;
ordinaryControl(x: Integer): Integer == ordinaryIdentity(Integer, x);
acceptDataType(T: DataType): Boolean == true;
courtesyControl(): Boolean == acceptDataType(Integer);
memberControl(): Boolean == Int128 has WideArithmetic;
alternateControl(): Alternate128 == one()$Alternate128;

tag128(x: Int128): SingleInteger == 1;
tag128(x: Alternate128): SingleInteger == 2;
identityControl(): Boolean == {
        import from SingleInteger;
        tag128(one()$Int128) = 1 and tag128(one()$Alternate128) = 2;
}

-- These fixture-only casts are identities between each proven private scalar
-- Rep and its domain. Neither exposes Rep as a public associated type.
category128(x: Int128$MachineNew): Int128$MachineNew ==
        identity(x pretend Named128)$Named128 pretend Int128$MachineNew;
category64(x: Int64$MachineNew): Int64$MachineNew ==
        identity(x pretend Named64)$Named64 pretend Int64$MachineNew;
categoryExtra(x: Int128$MachineNew): Int128$MachineNew ==
        copy(x pretend NamedExtended128)$NamedExtended128 pretend Int128$MachineNew;
override128(x: Int128$MachineNew): Int128$MachineNew ==
        identity(x pretend Override128)$Override128 pretend Int128$MachineNew;

ClientAlias128: ExternalKindAlias == add {
        Rep == Int128$MachineNew;
        identity(x: %): % == x;
}
catAlias(x: Int128$MachineNew): Int128$MachineNew ==
        identity(x pretend AliasNamed128)$AliasNamed128 pretend Int128$MachineNew;
catLocal(x: Int128$MachineNew): Int128$MachineNew ==
        identity(x pretend ClientAlias128)$ClientAlias128 pretend Int128$MachineNew;
-- These assignments establish alias identity without a fixture-only cast.
domAlias(x: Named128): AliasExported128 == x;
domBack(x: AliasExported128): Named128 == x;
domRemote(x: ExternalDomainAlias): Named128 == x;

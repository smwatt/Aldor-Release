-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library GP "generic.ao"
#library WideProvider "wide.ao"
import from WideProvider;
macro Adapt == Generic$GP;
GI == Adapt(Integer);
GW == Adapt(Int128);
import from GI, GW, Partial(GI), Partial(GW), Boolean;

-- Bind once, so transport and Partial storage costs can be measured directly.
wrapInt: GI -> Partial(GI) == coerce;
getInt: Partial(GI) -> GI == retract;
wrapWide: GW -> Partial(GW) == coerce;
getWide: Partial(GW) -> GW == retract;

-- Selected single-constructor API, without the historical Generic bridge.
import from Partial(Integer), Partial(Int128);
wrapRawInt: Integer -> Partial(Integer) == coerce;
getRawInt: Partial(Integer) -> Integer == retract;
wrapRawWide: Int128 -> Partial(Int128) == coerce;
getRawWide: Partial(Int128) -> Int128 == retract;

-- Historical explicit Generic bridge; the selected Union API uses Partial(T).
partialInt(x: Integer): Integer == {
    p: Partial(GI) := coerce(coerce(x)@GI);
    assert(not failed? p);
    adapted: GI := retract p;
    retract adapted;
}
partialWide(x: Int128): Int128 == {
    p: Partial(GW) := coerce(coerce(x)@GW);
    assert(not failed? p);
    adapted: GW := retract p;
    retract adapted;
}
partialEmpty(): Boolean == failed?(failed@Partial(GW));

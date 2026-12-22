-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "aldorstd"
#library GenericProvider "generic.ao"
#library WideProvider "wide.ao"
import from WideProvider;
macro Adapt == Generic$GenericProvider;

GW == Adapt(Int128);
GI == Adapt(Integer);
GG == Adapt(GW);
import from GW, GI, GG;

-- Bind operation exports during initialization, outside transport samples.
adaptWide: Int128 -> GW == coerce$GW;
extractWide: GW -> Int128 == retract$GW;
adaptInteger: Integer -> GI == coerce$GI;
extractInteger: GI -> Integer == retract$GI;


wideAdapt(x: Int128): GW == coerce x;
wideGet(x: GW): Int128 == retract x;
wideRound(x: Int128): Int128 == retract(coerce(x)@GW);
wideNested(x: Int128): Int128 == {
    g: GW := coerce x;
    h: GG := coerce g;
    retract(retract(h)@GW);
}
integerAdapt(x: Integer): GI == coerce x;
integerGet(x: GI): Integer == retract x;
integerRound(x: Integer): Integer == retract(coerce(x)@GI);

-- Collection storage uses the existing ordinary Type constructor.
wideStored(x: Int128): () -> Int128 == {
    import from NewArray GW, Nat, Index;
    values: NewArray GW := new(1@Nat);
    set!(values, 0@Index, coerce(x)@GW);
    (): Int128 +-> retract(elt(values, 0@Index));
}

#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI, String
import { StoForceGC: () -> () } from Builtin

makeCell(): (() -> SI, SI -> ()) == {
    -- This forward reference must capture the same entry cell too.
    readCell(): SI == x;
    fluid x: SI := 11;
    writeCell(v: SI): () == { free x; x := v; }
    x := 12;
    (readCell, writeCell)
}
(getter, setter) := makeCell();
StoForceGC();
print << getter() << newline;
setter(13);
print << getter() << newline;
shadow(): SI == {
    fluid x: SI := 99;
    setter(14);
    print << getter() << newline;
    x
}
print << shadow() << newline;
print << getter() << newline;
-- Expected before the protected-closure checks: 12, 13, 14, 99, 14.

makeFromTry(): () -> SI == {
    fluid y: SI := 5;
    try {
        readOuter(): SI == y;
        readOuter
    } catch e in { throw e; never; } finally { y := 6; }
}
makeTryBound(): () -> SI == {
    try {
        fluid z: SI := 7;
        readInner(): SI == z;
        z := 8;
        readInner
    } catch e in { throw e; never; } finally { }
}
outer := makeFromTry();
inner := makeTryBound();
print << outer() << newline;
print << inner() << newline;

-- Top-level forward definitions are lexically enclosed too.
readTop(): SI == topCell;
fluid topCell: SI := 20;
probeTop(): () == {
    fluid topCell: SI := 99;
    print << readTop() << newline;
}
probeTop();

makeWhere(): () -> SI == readWhere where {
    readWhere(): SI == whereCell;
    fluid whereCell: SI := 21;
    whereCell := 22;
}
whereReader := makeWhere();
print << whereReader() << newline;

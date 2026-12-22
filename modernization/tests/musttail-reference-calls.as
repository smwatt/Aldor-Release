#pile
#include "axllib.as"
import from Integer, SingleInteger
import { StoForceGC: () -> () } from Builtin

macro IntCall == Integer -> Integer
macro IntPair == Integer -> (Integer, Integer)
macro Reentrant == (IntPair, Integer, Integer) -> Integer
macro Arr == PrimitiveArray Integer
macro ArrCall == Arr -> Arr
macro Pair == Record(lo: SingleInteger, hi: SingleInteger)
macro PairCall == Pair -> Pair

refIdentity(x: Integer): Integer == x
refApply(f: IntCall, x: Integer): Integer == f(x)
refCollect(x: Integer): Integer == { StoForceGC(); x }
refTail(f: IntCall, x: Integer): Integer == f(x)
refPair(x: Integer): (Integer, Integer) == (x, x)
refReentrant(p: IntPair, x: Integer, overwrite: Integer): Integer == {
        (first, second) := p(x);
        refPair(overwrite);
        first
}
makeCaptured(x: Integer): IntCall == {
        local saved: Integer := x;
        local getCaptured(y: Integer): Integer == { StoForceGC(); saved }
        getCaptured
}

arrIdentity(x: Arr): Arr == x
arrApply(f: ArrCall, x: Arr): Arr == f(x)
arrCollect(x: Arr): Arr == { StoForceGC(); x }

ptrIdentity(x: Pointer): Pointer == x
ptrApply(f: Pointer -> Pointer, x: Pointer): Pointer == f(x)

makePair(lo: SingleInteger, hi: SingleInteger): Pair == [lo, hi]
pairIdentity(p: Pair): Pair == p
pairApply(f: PairCall, p: Pair): Pair == {
        q: Pair := f(p);
        StoForceGC();
        q
}
pairTail(f: PairCall, p: Pair): Pair == f(p)
pairObserve(p: Pair): SingleInteger == { StoForceGC(); p.lo + p.hi }
pairUpdate(p: Pair, lo: SingleInteger): Pair == { p.lo := lo; p }
pairResults(p: Pair): (Pair, SingleInteger) == (p, p.hi)
makePairReader(p: Pair): SingleInteger -> SingleInteger == {
        local saved: Pair := p;
        reader(dummy: SingleInteger): SingleInteger == {
                StoForceGC();
                saved.lo
        };
        reader
}
recordRun(): SingleInteger == {
        p: Pair := makePair(19, 23);
        q: Pair := pairApply(pairIdentity, p);
        changed: Pair := pairUpdate(q, 31);
        (returned, high) := pairResults(changed);
        reader: SingleInteger -> SingleInteger := makePairReader(changed);
        if reader(0) = 31 and returned.hi = 23 and high = 23 and
           pairObserve(changed) = 54 then 0 else 1
}

main(): SingleInteger == 0

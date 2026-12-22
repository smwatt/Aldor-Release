---- foamcount.as: B41.6: private nonnegative runtime counts, not a Word alias
---- or public ABI.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- B41.6: private nonnegative runtime counts, not a Word alias or public ABI.
-- These private algorithms use a fixed 64-bit count, independently of Word.
-- Valid native sizes/indices fit this range on the supported runtime profiles.
-- Casts cross the existing SInt interface; no fields or signatures are retyped.
-- Encode only nonnegative sizes/valid indices; retain signed guards at entry.
macro {
        RtCount == Nat64$Machine;
        rtCount(n) == ((n)::(SInt$Machine) pretend RtCount);
        rtCountMachine(n) == ((n) pretend SInt$Machine);
        rtCountInteger(n) == (rtCountMachine(n)::SingleInteger);
        rtCountZero == (((0$Machine)@(SInt$Machine)) pretend RtCount);
        rtCountOne == (((1$Machine)@(SInt$Machine)) pretend RtCount);
        rtCountNext(n) == Nat64__Add(n,rtCountOne);
        rtCountPrev(n) == Nat64__Sub(n,rtCountOne);
        rtCountLess(a,b) == ((Nat64__LT(a,b) pretend Bool$Machine)::Boolean);
}
import {
        Nat64__Add: (RtCount,RtCount)->RtCount;
        Nat64__Sub: (RtCount,RtCount)->RtCount;
        Nat64__LT: (RtCount,RtCount)->Bits1$Machine;
} from Builtin;
